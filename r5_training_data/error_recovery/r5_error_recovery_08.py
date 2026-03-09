"""Round 5 — Error Recovery SFT Examples (Batch 08).

Nums 4140-4159 (20 examples).
Focus: version conflicts, environment issues, data format mismatches, auth failures.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, mt as _mt


EXAMPLES: List[Dict] = [

    # 4140: git clone fails → HTTPS fallback
    _mt(4140, "Clone the repo https://github.com/user/project",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.80 --- git clone with HTTPS is straightforward.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: git clone the HTTPS URL. (Risk: low, Time: moderate)\n"
        "Option B: Try SSH URL first. (Risk: medium, Time: moderate)\n"
        "Selection: Option A --- use the URL the user provided.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Repo cloned or not-found error if URL is wrong.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git clone https://github.com/user/project.git"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: fatal: repository 'https://github.com/user/project.git/' not found<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Repository not found at the given URL.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The repository `github.com/user/project` was not found. Either: (1) the URL is incorrect — double-check the username and repo name, (2) it's a private repository — you'll need authentication via `gh auth login` or a personal access token, (3) it was deleted or renamed. Can you verify the URL?<|im_end|>"),

    # 4141: code_execute pandas merge error → fix key column
    _mt(4141, "Merge these two CSV files on the 'id' column",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- merge on 'id' may have type mismatch issues.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Direct merge on 'id'. (Risk: medium --- type mismatch, Time: fast)\n"
        "Option B: Check dtypes first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try direct merge.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Merged dataframe or MergeError if types differ.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf1 = pd.read_csv(\\"users.csv\\")\\ndf2 = pd.read_csv(\\"orders.csv\\")\\nmerged = df1.merge(df2, on=\\"id\\")\\nprint(merged.head())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: MergeError: You are trying to merge on object and int64 columns. If you want to merge on mixed types, cast the column to the same type first.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Type mismatch on merge key --- one is string, other is int.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Cast both id columns to str before merge. (Risk: low)\n"
        "Option B: Cast both to int. (Risk: medium --- may lose data)\n"
        "Selection: Option A --- str is safe for all ID types.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Merge succeeds after type normalization.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf1 = pd.read_csv(\\"users.csv\\")\\ndf2 = pd.read_csv(\\"orders.csv\\")\\ndf1[\\"id\\"] = df1[\\"id\\"].astype(str)\\ndf2[\\"id\\"] = df2[\\"id\\"].astype(str)\\nmerged = df1.merge(df2, on=\\"id\\")\\nprint(f\\"Merged: {len(merged)} rows\\")\\nprint(merged.head())"}<|im_end|>'),

    # 4142: shell npm run build fails → show error
    _mt(4142, "Build the frontend project",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- npm run build may have TypeScript errors.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: npm run build directly. (Risk: medium --- may have type errors, Time: moderate)\n"
        "Option B: npm install first, then build. (Risk: low, Time: slow)\n"
        "Selection: Option A --- try build directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Build succeeds or TypeScript compilation errors.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\projects\\\\webapp && npm run build"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: TypeScript error in src/App.tsx(42,10):\nType \'string\' is not assignable to type \'number\'.\n  42 |   const count: number = data.total;\n     |          ^^^^^<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. TypeScript type error at line 42 of App.tsx --- data.total is string but assigned to number.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read the file around line 42 to see context. (Risk: low)\n"
        "Option B: Fix the type annotation blindly. (Risk: medium)\n"
        "Selection: Option A --- read the code context first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Code context around line 42 showing the type mismatch.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\projects\\\\webapp\\\\src\\\\App.tsx", "start_line": 38, "end_line": 48}<|im_end|>'),

    # 4143: shell docker-compose version mismatch
    _mt(4143, "Start the Docker Compose stack",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- docker-compose v1 syntax may be deprecated.\n"
        "TEMPORAL VARIANCE: MEDIUM\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: docker-compose up -d (v1 syntax). (Risk: medium --- may be v2 only, Time: moderate)\n"
        "Option B: docker compose up -d (v2 syntax). (Risk: low, Time: moderate)\n"
        "Selection: Option A --- try v1 syntax first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Stack starts or docker-compose not recognized (v2 only).\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker-compose up -d"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: docker-compose : The term 'docker-compose' is not recognized. Note: Docker Compose V2 uses 'docker compose' (without hyphen).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Docker Compose V2 uses 'docker compose' without hyphen.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use v2 syntax 'docker compose'. (Risk: low)\n"
        "Option B: Install v1 docker-compose. (Risk: medium)\n"
        "Selection: Option A --- v2 is the current standard.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Docker Compose stack starts in detached mode.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker compose up -d"}<|im_end|>'),

    # 4144: web_fetch JSON parse error → HTML page instead
    _mt(4144, "Fetch the API response from example.com/api/users",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.50 --- example.com is a placeholder domain.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the URL. (Risk: medium --- placeholder domain, Time: fast)\n"
        "Option B: Inform user that example.com is a placeholder. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try the fetch as requested.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: HTML placeholder page, not a JSON API.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://example.com/api/users"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: <!DOCTYPE html><html><head><title>Example Domain</title></head><body><h1>Example Domain</h1><p>This domain is for use in illustrative examples in documents.</p></body></html><|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Got HTML placeholder page, not JSON --- example.com is a reserved domain.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: That URL returned an HTML page, not a JSON API response. `example.com` is a reserved placeholder domain — it doesn't have a real API. Could you provide the actual API URL you want me to fetch?<|im_end|>"),

    # 4145: code_execute IndentationError → fix
    _mt(4145, "Run this Python: if True:\nprint('yes')",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.90 --- this code is missing indentation.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run the code as provided. (Risk: high --- IndentationError, Time: fast)\n"
        "Option B: Fix indentation first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- run as-is to show the error.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: IndentationError --- print needs indentation under if.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "if True:\\nprint(\'yes\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: IndentationError: expected an indented block after 'if' statement on line 1<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Missing indentation as predicted.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fix indentation and rerun. (Risk: low)\n"
        "Option B: Report the error. (Risk: low)\n"
        "Selection: Option A --- fix and execute the corrected code.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints 'yes' with correct indentation.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "if True:\\n    print(\'yes\')"}<|im_end|>'),

    # 4146: shell env var not set → inform user
    _mt(4146, "Use my DATABASE_URL to connect to the database",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.65 --- env var may not be set.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read DATABASE_URL env var. (Risk: medium --- may not be set, Time: fast)\n"
        "Option B: Check .env file for the value. (Risk: low, Time: fast)\n"
        "Selection: Option A --- check the environment variable directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Database URL string or empty output if not set.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "echo $env:DATABASE_URL"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \n<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. DATABASE_URL environment variable is not set.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The `DATABASE_URL` environment variable is not set. You need to configure it. Common format: `postgresql://user:password@localhost:5432/dbname`. You can set it with:\n```powershell\n$env:DATABASE_URL = \"postgresql://user:password@localhost:5432/mydb\"\n```\nOr add it permanently via System Environment Variables. Want me to help set it up?<|im_end|>"),

    # 4147: file_write YAML syntax error → validate
    _mt(4147, "Add a new service to my docker-compose.yml",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- need to read current config before modifying.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read current file, add service, validate. (Risk: low, Time: moderate)\n"
        "Option B: Append to file without reading. (Risk: high, Time: fast)\n"
        "Selection: Option A --- read first to understand the structure.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Current docker-compose.yml contents.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "docker-compose.yml"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: version: \"3.9\"\nservices:\n  db:\n    image: postgres:16\n    ports:\n      - \"5432:5432\"\n<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Simple compose file with one db service.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File rewritten with db and redis services.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "docker-compose.yml", "content": "version: \\"3.9\\"\\nservices:\\n  db:\\n    image: postgres:16\\n    ports:\\n      - \\"5432:5432\\"\\n  redis:\\n    image: redis:7-alpine\\n    ports:\\n      - \\"6379:6379\\"\\n"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: File written successfully.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. File written successfully.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: YAML validation passes.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker compose -f docker-compose.yml config --quiet 2>&1"}<|im_end|>'),

    # 4148: shell zip password protected → inform user
    _mt(4148, "Extract the archive protected.zip",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- ZIP may be password protected.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Expand-Archive to extract. (Risk: medium --- may be password protected, Time: fast)\n"
        "Option B: Use 7-Zip which supports passwords. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try standard extraction.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Files extracted or password-required error.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Expand-Archive -Path protected.zip -DestinationPath protected_content"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: The archive is password protected. Expand-Archive cannot extract password-protected ZIP files.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Archive is password protected and Expand-Archive cannot handle it.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The ZIP file is password protected. PowerShell's `Expand-Archive` doesn't support passwords. Options: (1) provide the password and I'll use 7-Zip: `7z x protected.zip -pYOUR_PASSWORD`, (2) install 7-Zip if not already installed: `winget install 7zip.7zip`. What's the password?<|im_end|>"),

    # 4149: code_execute import circular dependency → restructure
    _mt(4149, "Run the main module",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- module execution may have import issues.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: python -m myproject.main. (Risk: medium --- import issues, Time: fast)\n"
        "Option B: Check imports first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try direct execution.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Module runs or ImportError.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -m myproject.main"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ImportError: cannot import name 'process' from partially initialized module 'myproject.utils' (most likely due to a circular import)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Circular import between myproject modules.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Trace the import chain to identify the cycle. (Risk: low)\n"
        "Option B: Report the error and suggest fixes. (Risk: low)\n"
        "Selection: Option A --- identify the exact circular dependency.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Import chain showing which modules import each other.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"import ast, os; [print(f\'{f}: {[n.names[0].name for n in ast.walk(ast.parse(open(os.path.join(r,f)).read())) if isinstance(n, ast.ImportFrom) and n.module and \\\"myproject\\\" in n.module]}\') for r,d,files in os.walk(\'myproject\') for f in files if f.endswith(\'.py\')]\\""}<|im_end|>'),

    # 4150: shell — wrong path separator
    _mt(4150, "List files in /home/treyd/projects",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.50 --- /home/treyd is a Linux path, this is Windows.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List files at /home/treyd/projects. (Risk: high --- Linux path on Windows, Time: fast)\n"
        "Option B: Translate to Windows path. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt the given path.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Path not found error since this is Windows, not Linux.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem /home/treyd/projects"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Cannot find path '/home/treyd/projects' because it does not exist. This is Windows, not Linux.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Linux path on Windows --- need to translate to Windows equivalent.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Try C:\\Users\\treyd\\projects, fall back to Desktop. (Risk: low)\n"
        "Option B: Ask user for correct path. (Risk: low)\n"
        "Selection: Option A --- try common Windows equivalents.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Project directories found in Windows user profile.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\projects -ErrorAction SilentlyContinue; if (!$?) { Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop -Directory | Select-Object Name }"}<|im_end|>'),

    # 4151: web_search empty query → ask for clarification
    _mt(4151, "Search for that thing I was looking at",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.10 --- no specific search term provided.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: I'm not sure what you were looking at. Could you give me a more specific search term? For example, was it a website, a software tool, a programming concept, or something else?<|im_end|>"),

    # 4152: shell — Java not found
    _mt(4152, "Compile and run my Java program",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.65 --- Java JDK may not be installed.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: javac Main.java && java Main. (Risk: medium --- JDK may be missing, Time: fast)\n"
        "Option B: Check if Java is installed first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try compilation directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Java compiles and runs, or javac not found.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "javac Main.java && java Main"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: 'javac' is not recognized as an internal or external command.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Java JDK is not installed on this system.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Java (JDK) is not installed on this system. I can install it with: `winget install Oracle.JDK.21` or `winget install Microsoft.OpenJDK.21` (free, open-source alternative). Which do you prefer?<|im_end|>"),

    # 4153: shell git fetch fails → authentication expired
    _mt(4153, "Pull the latest changes from GitHub",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.80 --- git pull origin main is standard.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: git pull origin main. (Risk: medium --- auth may be expired, Time: moderate)\n"
        "Option B: Check git remote config first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try pulling directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Changes pulled or authentication failure.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git pull origin main"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: remote: Support for password authentication was removed on August 13, 2021.\nfatal: Authentication failed for 'https://github.com/user/repo.git/'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. GitHub password authentication is no longer supported.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: GitHub no longer accepts password authentication for git operations. You need to switch to: (1) **GitHub CLI**: Run `gh auth login` to authenticate, (2) **Personal Access Token**: Generate one at GitHub → Settings → Developer settings → Tokens, then use it as your password, or (3) **SSH**: Set up SSH keys with `ssh-keygen -t ed25519` and add the public key to GitHub. The easiest option is `gh auth login`.<|im_end|>"),

    # 4154: code_execute KeyboardInterrupt → handle gracefully
    _mt(4154, "Run a server that listens on port 5000",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- code_execute has a timeout for blocking processes.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run HTTP server in code_execute. (Risk: high --- will block and timeout, Time: 30s)\n"
        "Option B: Launch as background shell process. (Risk: low, Time: fast)\n"
        "Selection: Option A --- demonstrate the timeout issue.\n\n"
        "[INTEGRITY CHECK]\n"
        "A live server in code_execute will block until the 30-second timeout.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Execution timeout after 30 seconds.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from http.server import HTTPServer, SimpleHTTPRequestHandler\\nserver = HTTPServer((\\"\\", 5000), SimpleHTTPRequestHandler)\\nserver.serve_forever()"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Execution timed out after 30 seconds. The server is a blocking process that runs indefinitely.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Blocking server cannot run in code_execute.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: A live server can't run inside the code executor — it blocks until stopped and hits the 30-second timeout. Instead, I'll launch it as a background process using the shell so it runs independently. Want me to start it that way?<|im_end|>"),

    # 4155: file_read directory instead of file → correct
    _mt(4155, "Read the contents of the src directory",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.65 --- file_read expects a file path, not a directory.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read on 'src'. (Risk: medium --- may be a directory, Time: fast)\n"
        "Option B: List directory contents with shell. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try file_read to determine the type.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: IsADirectoryError since 'src' is a directory.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "src"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: IsADirectoryError: [Errno 21] Is a directory: 'src'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. 'src' is a directory, not a file.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List directory contents recursively with sizes. (Risk: low)\n"
        "Option B: Read specific files inside src. (Risk: low)\n"
        "Selection: Option A --- show the directory tree.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Recursive file list with relative paths and sizes.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem src -Recurse -File | Select-Object FullName, @{N='SizeKB';E={[math]::Round($_.Length/1KB,1)}} | Format-Table -AutoSize\"}<|im_end|>"),

    # 4156: shell python script with command-line args → missing args
    _mt(4156, "Run the migration script",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- migration scripts often require arguments.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: python migrate.py without args. (Risk: medium --- may need args, Time: fast)\n"
        "Option B: Check --help first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- run and see what happens.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Migration runs or missing-arguments error.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python migrate.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: usage: migrate.py [-h] --database DATABASE --direction {up,down}\nmigrate.py: error: the following arguments are required: --database, --direction<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Script requires --database and --direction arguments.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The migration script requires two arguments:\n- `--database`: Which database to migrate\n- `--direction`: `up` (apply migrations) or `down` (rollback)\n\nWhich database and direction? For example: `python migrate.py --database myapp --direction up`<|im_end|>"),

    # 4157: shell npm audit finds vulnerabilities → report
    _mt(4157, "Check my project for security vulnerabilities",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- npm audit is the standard security check.\n"
        "TEMPORAL VARIANCE: MEDIUM\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: npm audit to check vulnerabilities. (Risk: low, Time: fast)\n"
        "Option B: npm outdated to check versions. (Risk: low, Time: fast)\n"
        "Selection: Option A --- audit is the security-focused tool.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Vulnerability report with severity levels.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\projects\\\\webapp && npm audit"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: found 3 vulnerabilities (1 low, 1 moderate, 1 high)\n\nhigh: Prototype Pollution in lodash\nmoderate: Regular Expression Denial of Service in minimatch\nlow: Inefficient Regular Expression Complexity in nth-check<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found 3 vulnerabilities --- 1 high severity in lodash.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: npm audit fix will resolve auto-fixable vulnerabilities.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\projects\\\\webapp && npm audit fix"}<|im_end|>'),

    # 4158: multi-step: code fails, diagnose, fix, re-run
    _mt(4158, "Analyze the CSV file with pandas",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.80 --- pandas read_csv is standard.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read and describe the CSV. (Risk: medium --- malformed data possible, Time: fast)\n"
        "Option B: Check file structure first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try direct analysis.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: DataFrame statistics from describe() or parser error.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\\"data.csv\\")\\nprint(df.describe())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ParserError: Error tokenizing data. C error: Expected 5 fields in line 47, saw 6<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Line 47 has 6 fields instead of expected 5 --- malformed row.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Skip bad lines with on_bad_lines='warn'. (Risk: low)\n"
        "Option B: Read line 47 to investigate. (Risk: low)\n"
        "Selection: Option A --- skip the bad line and continue analysis.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: DataFrame loaded with the bad line skipped.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\\"data.csv\\", on_bad_lines=\\"warn\\")\\nprint(f\\"Shape: {df.shape}\\")\\nprint(df.describe())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Skipping line 47: expected 5 fields, saw 6\nShape: (99, 5)\ncount  mean  std  min  25%  50%  75%  max...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Loaded 99 rows with 1 bad line skipped.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The CSV had a malformed row at line 47 (6 fields instead of 5) — I skipped it and loaded the remaining 99 rows successfully. The data has 5 columns. Would you like me to show the full analysis or investigate the bad line?<|im_end|>"),

    # 4159: shell PowerShell remoting disabled
    _mt(4159, "Connect to the remote server via PowerShell remoting",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.60 --- WinRM may not be enabled on the remote host.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Enter-PSSession to remote server. (Risk: medium --- WinRM may be off, Time: fast)\n"
        "Option B: Test connectivity first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt the connection.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: PS session established or WinRM connection error.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Enter-PSSession -ComputerName server01"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Connecting to remote server server01 failed with the following error message: WinRM cannot complete the operation. Verify that the specified computer name is valid, that the computer is accessible over the network, and that WinRM is enabled.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. WinRM is not enabled or the host is unreachable.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: PowerShell remoting failed. Possible causes:\n1. **WinRM not enabled** on the remote server — run `Enable-PSRemoting -Force` on that machine\n2. **Network issue** — the server may be unreachable (check with `Test-NetConnection server01`)\n3. **Firewall** — port 5985 (HTTP) or 5986 (HTTPS) may be blocked\n4. **Authentication** — you may need to add the server to TrustedHosts: `Set-Item WSMan:\\localhost\\Client\\TrustedHosts -Value \"server01\"`\n\nWould you like me to check network connectivity first?<|im_end|>"),
]
