"""Round 5 — Error Recovery SFT Examples (Batch 08).

Nums 4140-4159 (20 examples).
Focus: version conflicts, environment issues, data format mismatches, auth failures.
"""

from typing import Dict, List

from r5_tool_calling_01 import _SYS


def _mt(num: int, user: str, turns: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"{turns}"
    )}


EXAMPLES: List[Dict] = [

    # 4140: git clone fails → HTTPS fallback
    _mt(4140, "Clone the repo https://github.com/user/project",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git clone repo | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git clone https://github.com/user/project.git"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: fatal: repository 'https://github.com/user/project.git/' not found<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:repo not found | XX:shell(404) | check if repo exists or is private\n"
        "ANSWER: The repository `github.com/user/project` was not found. Either: (1) the URL is incorrect — double-check the username and repo name, (2) it's a private repository — you'll need authentication via `gh auth login` or a personal access token, (3) it was deleted or renamed. Can you verify the URL?<|im_end|>"),

    # 4141: code_execute pandas merge error → fix key column
    _mt(4141, "Merge these two CSV files on the 'id' column",
        "<|im_start|>assistant\n"
        "THOUGHT: G:merge CSVs on id | OK | T:code_execute S:1/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf1 = pd.read_csv(\\"users.csv\\")\\ndf2 = pd.read_csv(\\"orders.csv\\")\\nmerged = df1.merge(df2, on=\\"id\\")\\nprint(merged.head())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: MergeError: You are trying to merge on object and int64 columns. If you want to merge on mixed types, cast the column to the same type first.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:type mismatch on merge key | XX:code_execute(MergeError) | cast to same type | T:code_execute S:2/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf1 = pd.read_csv(\\"users.csv\\")\\ndf2 = pd.read_csv(\\"orders.csv\\")\\ndf1[\\"id\\"] = df1[\\"id\\"].astype(str)\\ndf2[\\"id\\"] = df2[\\"id\\"].astype(str)\\nmerged = df1.merge(df2, on=\\"id\\")\\nprint(f\\"Merged: {len(merged)} rows\\")\\nprint(merged.head())"}<|im_end|>'),

    # 4142: shell npm run build fails → show error
    _mt(4142, "Build the frontend project",
        "<|im_start|>assistant\n"
        "THOUGHT: G:npm build | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\projects\\\\webapp && npm run build"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: TypeScript error in src/App.tsx(42,10):\nType \'string\' is not assignable to type \'number\'.\n  42 |   const count: number = data.total;\n     |          ^^^^^<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:TypeScript type error | H:line 42 of App.tsx, string vs number | XX:shell(type error) | show context | T:file_read S:2/2\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\projects\\\\webapp\\\\src\\\\App.tsx", "start_line": 38, "end_line": 48}<|im_end|>'),

    # 4143: shell docker-compose version mismatch
    _mt(4143, "Start the Docker Compose stack",
        "<|im_start|>assistant\n"
        "THOUGHT: G:docker-compose up | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker-compose up -d"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: docker-compose : The term 'docker-compose' is not recognized. Note: Docker Compose V2 uses 'docker compose' (without hyphen).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:V2 syntax, no hyphen | XX:shell(not recognized) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker compose up -d"}<|im_end|>'),

    # 4144: web_fetch JSON parse error → HTML page instead
    _mt(4144, "Fetch the API response from example.com/api/users",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch API users | OK | T:web_fetch S:1/1\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://example.com/api/users"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: <!DOCTYPE html><html><head><title>Example Domain</title></head><body><h1>Example Domain</h1><p>This domain is for use in illustrative examples in documents.</p></body></html><|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:got HTML, not JSON | H:example.com is a placeholder domain, not a real API\n"
        "ANSWER: That URL returned an HTML page, not a JSON API response. `example.com` is a reserved placeholder domain — it doesn't have a real API. Could you provide the actual API URL you want me to fetch?<|im_end|>"),

    # 4145: code_execute IndentationError → fix
    _mt(4145, "Run this Python: if True:\nprint('yes')",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run Python code | OK | T:code_execute S:1/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "if True:\\nprint(\'yes\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: IndentationError: expected an indented block after 'if' statement on line 1<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:missing indentation | XX:code_execute(IndentationError) | T:code_execute S:2/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "if True:\\n    print(\'yes\')"}<|im_end|>'),

    # 4146: shell env var not set → inform user
    _mt(4146, "Use my DATABASE_URL to connect to the database",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check DATABASE_URL | N:env var value | T:shell S:1/1\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "echo $env:DATABASE_URL"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \n<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:DATABASE_URL not set | XX:shell(empty env var)\n"
        "ANSWER: The `DATABASE_URL` environment variable is not set. You need to configure it. Common format: `postgresql://user:password@localhost:5432/dbname`. You can set it with:\n```powershell\n$env:DATABASE_URL = \"postgresql://user:password@localhost:5432/mydb\"\n```\nOr add it permanently via System Environment Variables. Want me to help set it up?<|im_end|>"),

    # 4147: file_write YAML syntax error → validate
    _mt(4147, "Add a new service to my docker-compose.yml",
        "<|im_start|>assistant\n"
        "THOUGHT: G:add service to docker-compose | N:current config | T:file_read S:1/3\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "docker-compose.yml"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: version: \"3.9\"\nservices:\n  db:\n    image: postgres:16\n    ports:\n      - \"5432:5432\"\n<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:add redis service | H:current has db service | T:file_write S:2/3\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "docker-compose.yml", "content": "version: \\"3.9\\"\\nservices:\\n  db:\\n    image: postgres:16\\n    ports:\\n      - \\"5432:5432\\"\\n  redis:\\n    image: redis:7-alpine\\n    ports:\\n      - \\"6379:6379\\"\\n"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: File written successfully.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:validate YAML | H:file written, verify syntax | T:shell S:3/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker compose -f docker-compose.yml config --quiet 2>&1"}<|im_end|>'),

    # 4148: shell zip password protected → inform user
    _mt(4148, "Extract the archive protected.zip",
        "<|im_start|>assistant\n"
        "THOUGHT: G:extract protected.zip | OK | T:shell S:1/1\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Expand-Archive -Path protected.zip -DestinationPath protected_content"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: The archive is password protected. Expand-Archive cannot extract password-protected ZIP files.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:password protected | XX:shell(password required)\n"
        "ANSWER: The ZIP file is password protected. PowerShell's `Expand-Archive` doesn't support passwords. Options: (1) provide the password and I'll use 7-Zip: `7z x protected.zip -pYOUR_PASSWORD`, (2) install 7-Zip if not already installed: `winget install 7zip.7zip`. What's the password?<|im_end|>"),

    # 4149: code_execute import circular dependency → restructure
    _mt(4149, "Run the main module",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run main module | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -m myproject.main"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ImportError: cannot import name 'process' from partially initialized module 'myproject.utils' (most likely due to a circular import)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:circular import | XX:shell(circular import) | identify the cycle | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"import ast, os; [print(f\'{f}: {[n.names[0].name for n in ast.walk(ast.parse(open(os.path.join(r,f)).read())) if isinstance(n, ast.ImportFrom) and n.module and \\\"myproject\\\" in n.module]}\') for r,d,files in os.walk(\'myproject\') for f in files if f.endswith(\'.py\')]\\""}<|im_end|>'),

    # 4150: shell — wrong path separator
    _mt(4150, "List files in /home/treyd/projects",
        "<|im_start|>assistant\n"
        "THOUGHT: G:list files | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem /home/treyd/projects"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Cannot find path '/home/treyd/projects' because it does not exist. This is Windows, not Linux.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Linux path on Windows | XX:shell(path not found) | translate to Windows path | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\projects -ErrorAction SilentlyContinue; if (!$?) { Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop -Directory | Select-Object Name }"}<|im_end|>'),

    # 4151: web_search empty query → ask for clarification
    _mt(4151, "Search for that thing I was looking at",
        "<|im_start|>assistant\n"
        "THOUGHT: G:vague search request | N:need to check context\n"
        "ANSWER: I'm not sure what you were looking at. Could you give me a more specific search term? For example, was it a website, a software tool, a programming concept, or something else?<|im_end|>"),

    # 4152: shell — Java not found
    _mt(4152, "Compile and run my Java program",
        "<|im_start|>assistant\n"
        "THOUGHT: G:compile Java | OK | T:shell S:1/1\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "javac Main.java && java Main"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: 'javac' is not recognized as an internal or external command.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Java not installed | XX:shell(javac not found)\n"
        "ANSWER: Java (JDK) is not installed on this system. I can install it with: `winget install Oracle.JDK.21` or `winget install Microsoft.OpenJDK.21` (free, open-source alternative). Which do you prefer?<|im_end|>"),

    # 4153: shell git fetch fails → authentication expired
    _mt(4153, "Pull the latest changes from GitHub",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git pull | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git pull origin main"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: remote: Support for password authentication was removed on August 13, 2021.\nfatal: Authentication failed for 'https://github.com/user/repo.git/'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:password auth removed | XX:shell(auth failed) | need token or SSH\n"
        "ANSWER: GitHub no longer accepts password authentication for git operations. You need to switch to: (1) **GitHub CLI**: Run `gh auth login` to authenticate, (2) **Personal Access Token**: Generate one at GitHub → Settings → Developer settings → Tokens, then use it as your password, or (3) **SSH**: Set up SSH keys with `ssh-keygen -t ed25519` and add the public key to GitHub. The easiest option is `gh auth login`.<|im_end|>"),

    # 4154: code_execute KeyboardInterrupt → handle gracefully
    _mt(4154, "Run a server that listens on port 5000",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run server on 5000 | OK | T:code_execute S:1/1\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from http.server import HTTPServer, SimpleHTTPRequestHandler\\nserver = HTTPServer((\\"\\", 5000), SimpleHTTPRequestHandler)\\nserver.serve_forever()"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Execution timed out after 30 seconds. The server is a blocking process that runs indefinitely.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:blocking server can't run in code_execute | XX:code_execute(timeout)\n"
        "ANSWER: A live server can't run inside the code executor — it blocks until stopped and hits the 30-second timeout. Instead, I'll launch it as a background process using the shell so it runs independently. Want me to start it that way?<|im_end|>"),

    # 4155: file_read directory instead of file → correct
    _mt(4155, "Read the contents of the src directory",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read src directory | OK | T:file_read S:1/2\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "src"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: IsADirectoryError: [Errno 21] Is a directory: 'src'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:src is a directory, list its contents | XX:file_read(is directory) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem src -Recurse -File | Select-Object @{N=\'RelativePath\';E={$_.FullName.Replace((Get-Location).Path + \\'\\\\\\', \\'\\')}}, @{N=\'SizeKB\';E={[math]::Round($_.Length/1KB,1)}} | Format-Table -AutoSize"}<|im_end|>'),

    # 4156: shell python script with command-line args → missing args
    _mt(4156, "Run the migration script",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run migration | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python migrate.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: usage: migrate.py [-h] --database DATABASE --direction {up,down}\nmigrate.py: error: the following arguments are required: --database, --direction<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:missing required args | XX:shell(missing args) | ask user\n"
        "ANSWER: The migration script requires two arguments:\n- `--database`: Which database to migrate\n- `--direction`: `up` (apply migrations) or `down` (rollback)\n\nWhich database and direction? For example: `python migrate.py --database myapp --direction up`<|im_end|>"),

    # 4157: shell npm audit finds vulnerabilities → report
    _mt(4157, "Check my project for security vulnerabilities",
        "<|im_start|>assistant\n"
        "THOUGHT: G:security audit | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\projects\\\\webapp && npm audit"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: found 3 vulnerabilities (1 low, 1 moderate, 1 high)\n\nhigh: Prototype Pollution in lodash\nmoderate: Regular Expression Denial of Service in minimatch\nlow: Inefficient Regular Expression Complexity in nth-check<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:3 vulnerabilities found | H:1 high (lodash), 1 moderate, 1 low | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\projects\\\\webapp && npm audit fix"}<|im_end|>'),

    # 4158: multi-step: code fails, diagnose, fix, re-run
    _mt(4158, "Analyze the CSV file with pandas",
        "<|im_start|>assistant\n"
        "THOUGHT: G:analyze CSV | OK | T:code_execute S:1/3\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\\"data.csv\\")\\nprint(df.describe())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ParserError: Error tokenizing data. C error: Expected 5 fields in line 47, saw 6<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:CSV has inconsistent columns | XX:code_execute(ParserError) | try error_bad_lines | T:code_execute S:2/3\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\\"data.csv\\", on_bad_lines=\\"warn\\")\\nprint(f\\"Shape: {df.shape}\\")\\nprint(df.describe())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Skipping line 47: expected 5 fields, saw 6\nShape: (99, 5)\ncount  mean  std  min  25%  50%  75%  max...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:loaded with 1 bad line skipped | H:99 rows, 5 cols, line 47 was malformed\n"
        "ANSWER: The CSV had a malformed row at line 47 (6 fields instead of 5) — I skipped it and loaded the remaining 99 rows successfully. The data has 5 columns. Would you like me to show the full analysis or investigate the bad line?<|im_end|>"),

    # 4159: shell PowerShell remoting disabled
    _mt(4159, "Connect to the remote server via PowerShell remoting",
        "<|im_start|>assistant\n"
        "THOUGHT: G:PS remoting to server | OK | T:shell S:1/1\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Enter-PSSession -ComputerName server01"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Connecting to remote server server01 failed with the following error message: WinRM cannot complete the operation. Verify that the specified computer name is valid, that the computer is accessible over the network, and that WinRM is enabled.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:WinRM not enabled or host unreachable | XX:shell(WinRM error)\n"
        "ANSWER: PowerShell remoting failed. Possible causes:\n1. **WinRM not enabled** on the remote server — run `Enable-PSRemoting -Force` on that machine\n2. **Network issue** — the server may be unreachable (check with `Test-NetConnection server01`)\n3. **Firewall** — port 5985 (HTTP) or 5986 (HTTPS) may be blocked\n4. **Authentication** — you may need to add the server to TrustedHosts: `Set-Item WSMan:\\localhost\\Client\\TrustedHosts -Value \"server01\"`\n\nWould you like me to check network connectivity first?<|im_end|>"),
]
