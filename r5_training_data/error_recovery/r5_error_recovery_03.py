"""Round 5 --- Error Recovery SFT Examples (Batch 03).

Nums 4040-4059 (20 examples).
Focus: timeout recovery, authentication failures, missing dependencies, corrupt data.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, mt as _mt


EXAMPLES: List[Dict] = [

    # 4040: web_search returns no results --- broaden query
    _mt(4040, "Find info about the XR-7900 graphics card benchmarks",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- XR-7900 is not a recognized GPU model.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search with exact model name. (Risk: medium, Time: fast)\n"
        "Option B: Broaden to likely intended model. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try exact match first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Results for XR-7900 benchmarks.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "XR-7900 graphics card benchmarks", "max_results": 5}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No results found for 'XR-7900 graphics card benchmarks'.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No results --- user likely meant AMD RX 7900 XT.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search for RX 7900 XT AMD GPU benchmarks. (Risk: low)\n"
        "Option B: Ask user to clarify model. (Risk: low)\n"
        "Selection: Option A --- RX 7900 XT is the closest match.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns AMD RX 7900 XT benchmark reviews.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "RX 7900 XT AMD GPU benchmark review 2025", "max_results": 5}<|im_end|>'),

    # 4041: file_read permission denied --- inform user
    _mt(4041, "Read the file C:\\Windows\\System32\\config\\SAM",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- SAM file is system-protected.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read the file directly. (Risk: high, Time: fast)\n"
        "Option B: Explain why this is protected. (Risk: none, Time: fast)\n"
        "Selection: Option A --- attempt read to demonstrate the restriction.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Access denied --- SAM is kernel-locked.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Windows\\\\System32\\\\config\\\\SAM"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Access denied. The file 'C:\\Windows\\System32\\config\\SAM' requires SYSTEM-level privileges.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. SAM file is locked by the OS kernel as expected.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The SAM (Security Account Manager) file is locked by Windows and cannot be read even with administrator privileges --- it requires SYSTEM-level access. This file contains hashed user passwords and is protected by the OS kernel. If you need to manage user accounts, use `net user` or the Computer Management console instead.<|im_end|>"),

    # 4042: shell command returns non-zero exit --- diagnose
    _mt(4042, "Run npm start in my project",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- project configuration unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run npm start directly. (Risk: medium, Time: fast)\n"
        "Option B: Read package.json first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt execution.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: npm start launches the development server.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\projects\\\\webapp && npm start"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: npm ERR! missing script: start\nnpm ERR! A complete log of this run can be found in: C:\\Users\\treyd\\AppData\\Local\\npm-cache\\_logs\\2026-03-06.log<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No start script defined in package.json.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read package.json to see available scripts. (Risk: low)\n"
        "Option B: Try common alternatives like npm run dev. (Risk: medium)\n"
        "Selection: Option A --- inspect what scripts are defined.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: package.json shows available npm scripts.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\projects\\\\webapp\\\\package.json"}<|im_end|>'),

    # 4043: code_execute import error --- install package first
    _mt(4043, "Use pandas to analyze my sales data",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- pandas may or may not be installed.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run pandas code directly. (Risk: medium, Time: fast)\n"
        "Option B: Check if pandas is installed first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt execution, install on failure.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Pandas loads and describes the data.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\\"sales.csv\\")\\nprint(df.describe())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ModuleNotFoundError: No module named 'pandas'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. pandas is not installed in the current Python environment.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Install pandas then retry. (Risk: low)\n"
        "Option B: Use csv stdlib module instead. (Risk: medium)\n"
        "Selection: Option A --- install the library the user requested.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: pip install pandas succeeds.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install pandas"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Successfully installed pandas-2.2.1 numpy-1.26.4 python-dateutil-2.9.0 pytz-2024.1 six-1.16.0<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. pandas installed successfully.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: pandas analysis now succeeds.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\\"sales.csv\\")\\nprint(df.describe())"}<|im_end|>'),

    # 4044: web_fetch SSL certificate error --- inform user
    _mt(4044, "Fetch data from https://internal.corp.local/api/data",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- internal server likely has self-signed cert.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fetch directly. (Risk: medium, Time: fast)\n"
        "Option B: Use curl with -k flag. (Risk: medium, Time: fast)\n"
        "Selection: Option A --- try standard fetch.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: SSL error due to self-signed certificate.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://internal.corp.local/api/data"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: SSL: CERTIFICATE_VERIFY_FAILED --- self-signed certificate in chain<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Self-signed certificate as predicted for internal server.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The internal server at `internal.corp.local` uses a self-signed SSL certificate that my HTTP client doesn't trust. This is common for internal corporate APIs. Options: (1) Add the corporate CA certificate to the system trust store, (2) contact your IT department for the CA bundle, or (3) if this is a development server, use `curl -k` to bypass verification temporarily (not recommended for production).<|im_end|>"),

    # 4045: container_control docker not found --- suggest installation
    _mt(4045, "Start a Redis container",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- Docker installation status unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run Redis container directly. (Risk: medium, Time: fast)\n"
        "Option B: Check if Docker is installed first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt the run command.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Redis container starts on port 6379.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "target": "docker", "command": "docker run -d --name redis -p 6379:6379 redis:latest"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: 'docker' is not recognized as an internal or external command.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Docker is not installed on this system.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Docker is not installed on this system. To install it: (1) Download Docker Desktop from docker.com, or (2) I can install it via winget with `winget install Docker.DockerDesktop`. After installation, Docker Desktop needs to be running before you can use container commands. Want me to install it?<|im_end|>"),

    # 4046: calculator division by zero --- explain
    _mt(4046, "What's 100 divided by the number of errors, which is 0?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- 100/0 is mathematically undefined.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Calculate 100/0 to demonstrate. (Risk: medium, Time: fast)\n"
        "Option B: Explain directly. (Risk: none, Time: fast)\n"
        "Selection: Option A --- demonstrate via tool.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: ZeroDivisionError.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "100 / 0"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ZeroDivisionError: division by zero<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Division by zero as expected.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Division by zero is mathematically undefined --- you can't divide 100 into zero groups. Since you have zero errors, there's no meaningful \"per error\" metric. You could report it as \"100 operations with 0 errors\" or use a success rate of 100% instead.<|im_end|>"),

    # 4047: shell git push rejected --- pull first
    _mt(4047, "Push my changes to the remote",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- remote state is unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Push directly. (Risk: medium, Time: fast)\n"
        "Option B: Pull first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt push.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Push succeeds.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git push origin main"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ! [rejected]        main -> main (non-fast-forward)\nerror: failed to push some refs to 'origin'\nhint: Updates were rejected because the tip of your current branch is behind its remote counterpart.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Remote has commits not in local branch.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Pull with rebase then push. (Risk: low)\n"
        "Option B: Pull with merge then push. (Risk: low)\n"
        "Selection: Option A --- rebase keeps clean history.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Rebase succeeds and updates local branch.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git pull --rebase origin main"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Successfully rebased and updated refs/heads/main.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Rebase succeeded.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Push now succeeds.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git push origin main"}<|im_end|>'),

    # 4048: file_write path doesn't exist --- create directory first
    _mt(4048, "Save this note to ~/Documents/notes/2026/march/daily.txt",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- directory tree may not exist.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Write file directly. (Risk: medium, Time: fast)\n"
        "Option B: Create directory tree first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt write.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File written to the path.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Documents\\\\notes\\\\2026\\\\march\\\\daily.txt", "content": "Daily notes for March 6, 2026\\n"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\treyd\\Documents\\notes\\2026\\march\\daily.txt' --- parent directory does not exist.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Parent directory tree does not exist.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Create directory with -Force and write file. (Risk: low)\n"
        "Option B: Use a different existing path. (Risk: low)\n"
        "Selection: Option A --- create the requested path.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Directory created and file written.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -ItemType Directory -Path C:\\\\Users\\\\treyd\\\\Documents\\\\notes\\\\2026\\\\march -Force; Set-Content -Path C:\\\\Users\\\\treyd\\\\Documents\\\\notes\\\\2026\\\\march\\\\daily.txt -Value \'Daily notes for March 6, 2026\'"}<|im_end|>'),

    # 4049: screen_interact click on wrong coordinates --- verify and retry
    _mt(4049, "Click the Start button",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- Start button position depends on taskbar config.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Click estimated position. (Risk: medium, Time: fast)\n"
        "Option B: Find Start button with ui_inspect first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- try standard position.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Start menu opens.\n\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 24, "y": 1060}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Clicked at (24, 1060).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: UNKNOWN. Click registered but need to verify if Start menu opened.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Verify_screen confirms Start menu visibility.\n\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"query": "Is the Windows Start menu visible?"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No, the Start menu is not visible. The click may have missed the button. The taskbar is at the bottom of the screen but the Start icon appears to be at approximately (28, 1050).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Coordinates (24, 1060) missed the Start button. Correct position is (28, 1050).\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Click corrected coordinates. (Risk: low)\n"
        "Option B: Use keyboard shortcut Win key. (Risk: low)\n"
        "Selection: Option A --- use the VLM-reported coordinates.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Click at (28, 1050) opens Start menu.\n\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 28, "y": 1050}<|im_end|>'),

    # 4050: academic_search returns no results --- try alternate terms
    _mt(4050, "Find papers about neural network pruning for edge devices",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- specific academic queries may need refinement.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search with specific terms. (Risk: medium, Time: fast)\n"
        "Option B: Use broader terms. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try specific terms first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns papers on NN pruning for edge deployment.\n\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "neural network pruning edge deployment", "max_results": 5}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No results found. The search returned empty results.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No results --- query terms may be too narrow.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Broaden to model compression and quantization. (Risk: low)\n"
        "Option B: Try web_search instead. (Risk: low)\n"
        "Selection: Option A --- use related broader terms.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Broader terms return model compression papers.\n\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "model compression pruning quantization mobile inference", "max_results": 5}<|im_end|>'),

    # 4051: browser_interact page not loaded --- navigate first
    _mt(4051, "Click the login button on the website",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- browser session state unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Click login button directly. (Risk: medium, Time: fast)\n"
        "Option B: Check browser state first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt the click.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Login button clicked.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "button.login, a.login, #login-btn"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: No browser session active. Please navigate to a page first.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No browser session is active.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: need more info from user.\n\n"
        "ANSWER: There's no browser session active. Which website do you want me to open? Give me the URL and I'll navigate there, then click the login button for you.<|im_end|>"),

    # 4052: shell command timeout --- suggest background execution
    _mt(4052, "Run the full test suite",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- test suite duration unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run pytest with default timeout. (Risk: medium, Time: unknown)\n"
        "Option B: Run with extended timeout. (Risk: low, Time: unknown)\n"
        "Selection: Option A --- try default timeout.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Tests run and produce results.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && pytest tests/ -x -q"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Command timed out after 120 seconds. The test suite appears to take longer than the default timeout allows.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Full test suite exceeds 120s timeout.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Retry with 600s timeout. (Risk: low)\n"
        "Option B: Run a subset of tests. (Risk: low)\n"
        "Selection: Option A --- user wants full suite.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Tests complete within 10 minutes.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && pytest tests/ -x -q --timeout=600", "timeout": 600}<|im_end|>'),

    # 4053: code_execute FileNotFoundError --- check for correct path
    _mt(4053, "Read and summarize the data in report.csv",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- file location unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read from current directory. (Risk: medium, Time: fast)\n"
        "Option B: Search for the file first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- try current directory.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: CSV loads and prints column info.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import csv\\nwith open(\\"report.csv\\") as f:\\n    reader = csv.DictReader(f)\\n    rows = list(reader)\\n    print(f\\"Columns: {reader.fieldnames}\\")\\n    print(f\\"Rows: {len(rows)}\\")"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: FileNotFoundError: [Errno 2] No such file or directory: 'report.csv'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. report.csv not in current directory.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search user directories for report.csv. (Risk: low)\n"
        "Option B: Ask user for the path. (Risk: low)\n"
        "Selection: Option A --- search automatically.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Find report.csv location.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd -Recurse -Filter report.csv -File -ErrorAction SilentlyContinue | Select-Object FullName"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: FullName\n--------\nC:\\Users\\treyd\\Documents\\report.csv<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found report.csv at Documents/report.csv.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: CSV loads from correct path.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import csv\\nwith open(\\"C:/Users/treyd/Documents/report.csv\\") as f:\\n    reader = csv.DictReader(f)\\n    rows = list(reader)\\n    print(f\\"Columns: {reader.fieldnames}\\")\\n    print(f\\"Rows: {len(rows)}\\")\\n    for row in rows[:3]:\\n        print(row)"}<|im_end|>'),

    # 4054: dns_intel timeout --- retry with different server
    _mt(4054, "Look up the DNS records for slowdomain.example",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- unknown domain may be slow or nonexistent.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: DNS lookup with dns_intel. (Risk: medium, Time: depends on server)\n"
        "Option B: Use PowerShell Resolve-DnsName. (Risk: low, Time: fast)\n"
        "Selection: Option A --- use dedicated tool.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns DNS A records.\n\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "slowdomain.example", "record_type": "A"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: DNS query timed out after 10 seconds.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. DNS query timed out --- default DNS server may be slow.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use Google DNS (8.8.8.8) via PowerShell. (Risk: low)\n"
        "Option B: Retry dns_intel with longer timeout. (Risk: low)\n"
        "Selection: Option A --- explicit public DNS server.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Google DNS resolves the domain faster.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Resolve-DnsName slowdomain.example -DnsOnly -Server 8.8.8.8 -ErrorAction SilentlyContinue"}<|im_end|>'),

    # 4055: window_control no matching window --- list windows
    _mt(4055, "Maximize the Chrome window",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- Chrome may not be running.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Maximize directly. (Risk: medium, Time: fast)\n"
        "Option B: Check if Chrome is open. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt maximize.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Chrome window maximized.\n\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "maximize", "window_name": "Chrome"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: No window found matching 'Chrome'. The application may not be running.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Chrome is not running.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Launch Chrome. (Risk: low)\n"
        "Option B: Inform user. (Risk: none)\n"
        "Selection: Option A --- user wants Chrome, launch it.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Chrome launches.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "chrome"}<|im_end|>'),

    # 4056: shell PowerShell cmdlet not found --- use alternative
    _mt(4056, "Check my battery level",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- no standard Get-Battery cmdlet.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Try Get-Battery cmdlet. (Risk: high, Time: fast)\n"
        "Option B: Use WMI/CIM query. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try the intuitive cmdlet name.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns battery percentage.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Battery"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: The term 'Get-Battery' is not recognized as the name of a cmdlet, function, script file, or operable program.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No Get-Battery cmdlet exists in PowerShell.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use Win32_Battery WMI class. (Risk: low)\n"
        "Option B: Use powercfg command. (Risk: low)\n"
        "Selection: Option A --- WMI provides structured data.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns battery charge, status, and estimated runtime.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance Win32_Battery | Select-Object @{N=\'Charge\';E={$_.EstimatedChargeRemaining}}, @{N=\'Status\';E={$_.BatteryStatus}}, @{N=\'Runtime_Min\';E={$_.EstimatedRunTime}}"}<|im_end|>'),

    # 4057: network_monitor no interfaces --- inform user
    _mt(4057, "Monitor my network traffic",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- packet capture requires Npcap.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Start network capture. (Risk: medium, Time: moderate)\n"
        "Option B: Use built-in netstat/Get-NetTCPConnection. (Risk: low, Time: fast)\n"
        "Selection: Option A --- user wants traffic monitoring.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Captures 30 seconds of network traffic.\n\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "capture", "duration": 30}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: No network interfaces available for capture. Ensure Npcap or WinPcap is installed.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Npcap/WinPcap not installed --- packet capture driver missing.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Network packet capture requires Npcap (or WinPcap) to be installed. You can download Npcap from https://npcap.com. In the meantime, I can show you active connections and bandwidth usage using built-in Windows tools --- would you like me to do that instead?<|im_end|>"),

    # 4058: software_control package not found --- search for correct ID
    _mt(4058, "Install Slack",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Slack is a common package.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Install with display name. (Risk: medium, Time: fast)\n"
        "Option B: Search for exact package ID first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- try direct name.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Slack installs successfully.\n\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "install", "package": "Slack"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: No package found matching 'Slack'. Multiple packages may match --- use the exact package identifier.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. winget requires exact package ID, not display name.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search winget for Slack package ID. (Risk: low)\n"
        "Option B: Try SlackTechnologies.Slack. (Risk: low)\n"
        "Selection: Option A --- search to find the exact ID.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: winget search shows Slack package IDs.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "winget search Slack --source winget"}<|im_end|>'),

    # 4059: file_read encoding error --- try different encoding
    _mt(4059, "Read the file legacy_data.txt",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- older files may not be UTF-8.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read with default UTF-8. (Risk: medium, Time: fast)\n"
        "Option B: Detect encoding first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- try UTF-8 first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns file contents.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "legacy_data.txt"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: UnicodeDecodeError: 'utf-8' codec can't decode byte 0x80 in position 42: invalid start byte<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. File is not UTF-8 encoded --- byte 0x80 suggests Latin-1 or Windows-1252.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read with latin-1 encoding via code_execute. (Risk: low)\n"
        "Option B: Detect encoding with chardet. (Risk: low)\n"
        "Selection: Option A --- latin-1 decodes all byte values.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File contents decoded with latin-1.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "with open(\\"legacy_data.txt\\", encoding=\\"latin-1\\") as f:\\n    content = f.read()\\nprint(content[:2000])"}<|im_end|>'),
]
