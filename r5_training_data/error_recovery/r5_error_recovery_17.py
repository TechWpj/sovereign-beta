"""Round 5 — Error Recovery SFT Examples (Batch 17).

Nums 4320-4339 (20 examples).
Focus: database errors, API pagination, encoding mismatches, version conflicts, cloud service errors.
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

    # 4320: sqlite locked database
    _mt(4320, "Count the entries in my tasks database",
        "<|im_start|>assistant\n"
        "THOUGHT: G:count database entries | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import sqlite3\\nconn = sqlite3.connect(\'C:/Users/treyd/OneDrive/Desktop/sovereign/tasks.db\')\\ncursor = conn.execute(\'SELECT COUNT(*) FROM tasks\')\\nprint(cursor.fetchone()[0])\\nconn.close()"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: database is locked<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:database locked | H:another process has lock | N:use timeout or WAL mode | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import sqlite3\\nconn = sqlite3.connect(\'C:/Users/treyd/OneDrive/Desktop/sovereign/tasks.db\', timeout=10)\\ncursor = conn.execute(\'SELECT COUNT(*) FROM tasks\')\\nprint(f\'Total tasks: {cursor.fetchone()[0]}\')\\nconn.close()"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Total tasks: 847<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:got count with timeout | success\n"
        "ANSWER: Your tasks database has **847 entries**. The database was briefly locked by another process, but I connected with a timeout parameter to wait for the lock to clear.<|im_end|>"),

    # 4321: API returns paginated results but user wants all
    _mt(4321, "Get all open issues from the sovereign repo",
        "<|im_start|>assistant\n"
        "THOUGHT: G:get all open issues | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "gh issue list --repo TechWpj/sovereign --state open"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Showing 30 of 52 issues\n#52 Fix embedding model loading\n#51 Add DAG retry logic\n...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:only got 30/52 | H:default pagination limit | N:use --limit flag | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "gh issue list --repo TechWpj/sovereign --state open --limit 100"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: #52 Fix embedding model loading  enhancement  2026-03-05\n#51 Add DAG retry logic  bug  2026-03-04\n... (52 issues listed)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:all 52 issues retrieved | success\n"
        "ANSWER: Found all **52 open issues** in the sovereign repo. Used `--limit 100` to override the default 30-item pagination. Want me to filter by label or sort them differently?<|im_end|>"),

    # 4322: pip install fails due to conflicting numpy versions
    _mt(4322, "Install scikit-learn for my project",
        "<|im_start|>assistant\n"
        "THOUGHT: G:install scikit-learn | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install scikit-learn"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Cannot install scikit-learn==1.4.0 because these package versions have conflicting dependencies.\nThe conflict is caused by:\n    pandas 2.1.4 depends on numpy>=1.23.2\n    scikit-learn 1.4.0 depends on numpy>=1.19.5\n    existing numpy 1.22.0 conflicts<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:numpy version conflict | H:numpy 1.22 too old for pandas | N:upgrade numpy first | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install --upgrade numpy && pip install scikit-learn"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Successfully installed numpy-1.26.4\nSuccessfully installed scikit-learn-1.4.0<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:both installed after numpy upgrade | success\n"
        "ANSWER: Installed **scikit-learn 1.4.0** successfully. Had to upgrade NumPy from 1.22.0 to 1.26.4 first to resolve a version conflict with pandas. Everything should be compatible now.<|im_end|>"),

    # 4323: JSON response is actually HTML (API error page)
    _mt(4323, "Fetch the weather forecast from our internal API",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch weather forecast | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "http://localhost:5000/api/weather/forecast"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: <!DOCTYPE html><html><head><title>502 Bad Gateway</title></head><body><h1>502 Bad Gateway</h1><p>The upstream server is not responding.</p></body></html><|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:got 502 HTML instead of JSON | H:upstream service down | N:check if backend is running | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process python | Where-Object { $_.MainWindowTitle -like \'*weather*\' -or $_.CommandLine -like \'*weather*\' } ; netstat -ano | Select-String \':5000\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: TCP    0.0.0.0:5000    0.0.0.0:0    LISTENING    8432<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:port 5000 is listening but returning 502 | H:reverse proxy up, upstream down\n"
        "ANSWER: The weather API is returning a **502 Bad Gateway** error. The reverse proxy on port 5000 is running, but the upstream weather service it forwards to is not responding. Possible fixes:\n\n1. **Restart the weather backend service** behind the proxy\n2. **Check the proxy config** to verify the upstream URL is correct\n3. **Check logs** of both the proxy and the weather service\n\nWant me to check the proxy configuration or service logs?<|im_end|>"),

    # 4324: git push rejected due to divergent branches
    _mt(4324, "Push my changes to the remote",
        "<|im_start|>assistant\n"
        "THOUGHT: G:push to remote | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git push origin main"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ! [rejected]        main -> main (non-fast-forward)\nerror: failed to push some refs to 'https://github.com/TechWpj/sovereign.git'\nhint: Updates were rejected because the tip of your current branch is behind\nhint: its remote counterpart.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:push rejected | H:remote has commits we don't have | N:pull --rebase then push | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git pull --rebase origin main"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Successfully rebased and updated refs/heads/main.\nCurrent branch main is up to date.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:rebased successfully | N:now push | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git push origin main"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: To https://github.com/TechWpj/sovereign.git\n   a3f12b8..d9c4e21  main -> main<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:push succeeded after rebase | done\n"
        "ANSWER: Changes pushed successfully. The remote had new commits, so I rebased your local changes on top of them first, then pushed. Your branch is now up to date with origin/main.<|im_end|>"),

    # 4325: CSV with mixed encodings
    _mt(4325, "Read the customer data CSV and show me the first few rows",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read CSV file | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'C:/Users/treyd/OneDrive/Desktop/customer_data.csv\')\\nprint(df.head())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: UnicodeDecodeError: 'utf-8' codec can't decode byte 0xe9 in position 847: invalid continuation byte<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:encoding error | H:file not UTF-8, likely Latin-1 | N:detect encoding or try latin-1 | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'C:/Users/treyd/OneDrive/Desktop/customer_data.csv\', encoding=\'latin-1\')\\nprint(df.head().to_string())\\nprint(f\'\\\\nTotal rows: {len(df)}, Columns: {list(df.columns)}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION:   CustomerID         Name        City  Revenue\n0       1001  José García      Madrid  12500.0\n1       1002  François Müller  Zürich  8700.0\n2       1003  Sarah O'Brien    Dublin  15200.0\n\nTotal rows: 2847, Columns: ['CustomerID', 'Name', 'City', 'Revenue']<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:read successfully with latin-1 | accented names preserved\n"
        "ANSWER: Here are the first rows of your customer data:\n\n| CustomerID | Name | City | Revenue |\n|---|---|---|---|\n| 1001 | José García | Madrid | 12,500 |\n| 1002 | François Müller | Zürich | 8,700 |\n| 1003 | Sarah O'Brien | Dublin | 15,200 |\n\nThe file has **2,847 rows** and 4 columns. It uses Latin-1 encoding (common for European names with accents). Want me to analyze the data?<|im_end|>"),

    # 4326: docker compose up fails - port already in use
    _mt(4326, "Start the development environment with docker compose",
        "<|im_start|>assistant\n"
        "THOUGHT: G:docker compose up | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && docker compose up -d"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Creating network \"sovereign_default\"\nCreating sovereign_redis_1 ... done\nCreating sovereign_postgres_1 ... error\nERROR: Ports are not available: exposing port TCP 0.0.0.0:5432 -> 0.0.0.0:0: listen tcp 0.0.0.0:5432: bind: Only one usage of each socket address is normally permitted.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:port 5432 conflict | H:postgres port in use | N:find what's using it | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "netstat -ano | Select-String \':5432\' | Select-String \'LISTENING\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION:   TCP    0.0.0.0:5432    0.0.0.0:0    LISTENING    6120<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:PID 6120 on port 5432 | N:identify the process | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process -Id 6120 | Select-Object ProcessName, Id, Path"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ProcessName  Id  Path\n-----------  --  ----\npostgres     6120  C:\\Program Files\\PostgreSQL\\16\\bin\\postgres.exe<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:local PostgreSQL 16 running on 5432 | H:conflicts with docker postgres\n"
        "ANSWER: Docker compose failed because a **local PostgreSQL 16** instance (PID 6120) is already using port 5432. Options:\n\n1. **Stop local PostgreSQL**: `net stop postgresql-x64-16` (then `docker compose up -d`)\n2. **Change the docker port**: Edit `docker-compose.yml` to map to a different port (e.g., `5433:5432`)\n3. **Use the local PostgreSQL** instead of the Docker one\n\nRedis started fine. Which approach do you prefer?<|im_end|>"),

    # 4327: web_search returns no results for misspelled query
    _mt(4327, "Search for infomration about FastAPI middlware",
        "<|im_start|>assistant\n"
        "THOUGHT: G:search FastAPI middleware | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "infomration about FastAPI middlware"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No results found for 'infomration about FastAPI middlware'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no results | H:user query has typos (infomration, middlware) | N:fix spelling | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "FastAPI middleware tutorial 2026"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1. FastAPI Middleware Guide - Official Docs (fastapi.tiangolo.com)\n2. How to Write Custom Middleware in FastAPI (realpython.com)\n3. FastAPI Middleware Best Practices (dev.to)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:found results after fixing spelling | success\n"
        "ANSWER: Found several resources on FastAPI middleware:\n\n1. **Official Docs** — fastapi.tiangolo.com middleware guide\n2. **Real Python** — Custom middleware tutorial\n3. **Dev.to** — Best practices article\n\nWant me to fetch any of these for a detailed summary?<|im_end|>"),

    # 4328: attempting to read a binary file as text
    _mt(4328, "Show me the contents of the model file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read model file | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\finetuned_models\\\\model.gguf"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [Binary content detected - file contains non-printable characters. Size: 9.2 GB]<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:binary file can't be displayed as text | H:GGUF is binary model format | N:show metadata instead | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"import struct; f = open(\'C:/Users/treyd/OneDrive/Desktop/sovereign/finetuned_models/model.gguf\', \'rb\'); magic = f.read(4); ver = struct.unpack(\'<I\', f.read(4))[0]; print(f\'Magic: {magic}\\nVersion: {ver}\\nSize: {f.seek(0,2)/1024**3:.1f} GB\'); f.close()\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Magic: b'GGUF'\nVersion: 3\nSize: 9.2 GB<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:extracted GGUF metadata | binary model file\n"
        "ANSWER: That's a **binary GGUF model file** — it can't be displayed as text. Here's what I found:\n\n- **Format**: GGUF v3\n- **Size**: 9.2 GB\n- **Type**: Quantized language model\n\nTo inspect model details (architecture, quantization type, tensor info), use `llama.cpp`'s metadata reader. Want me to run that?<|im_end|>"),

    # 4329: regex fails on multiline content
    _mt(4329, "Find all function definitions in the react.py file using regex",
        "<|im_start|>assistant\n"
        "THOUGHT: G:extract function defs with regex | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re\\nwith open(\'C:/Users/treyd/OneDrive/Desktop/sovereign/sovereign_titan/agents/react.py\') as f:\\n    content = f.read()\\nmatches = re.findall(r\'def \\\\w+\\\\(.*\\\\):\', content)\\nfor m in matches:\\n    print(m)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: def __init__(self, config: Dict, tools: ToolRegistry):\ndef run(self, user_input: str) -> str:\ndef _parse_action(self, text: str) -> Tuple[\n(only 3 matches, expected ~80 functions)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:only 3 matches | H:regex doesn't match multiline signatures | N:use re.DOTALL or match just def name | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re\\nwith open(\'C:/Users/treyd/OneDrive/Desktop/sovereign/sovereign_titan/agents/react.py\') as f:\\n    content = f.read()\\nmatches = re.findall(r\'^ {4}def (\\\\w+)\\\\(\', content, re.MULTILINE)\\nprint(f\'Found {len(matches)} methods:\')\\nfor i, m in enumerate(matches, 1):\\n    print(f\'  {i}. {m}()\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Found 82 methods:\n  1. __init__()\n  2. run()\n  3. run_streaming()\n  4. _parse_action()\n  ...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:found all 82 methods | H:used MULTILINE flag and simpler pattern\n"
        "ANSWER: Found **82 method definitions** in react.py. The initial regex only matched 3 because function signatures that span multiple lines (with long parameter lists) didn't match `def \\w+\\(.*\\):` on a single line. Used `re.MULTILINE` with a simpler pattern matching just `def name(` at the correct indentation. Want the full list?<|im_end|>"),

    # 4330: permission denied writing to Program Files
    _mt(4330, "Create a config file in the application directory",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create config file | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Program Files\\\\MyApp\\\\config.yaml", "content": "database:\\n  host: localhost\\n  port: 5432\\nlogging:\\n  level: INFO"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: [WinError 5] Access is denied: 'C:\\\\Program Files\\\\MyApp\\\\config.yaml'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:access denied | H:Program Files requires admin | N:write to user-writable location instead | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\AppData\\\\Local\\\\MyApp\\\\config.yaml", "content": "database:\\n  host: localhost\\n  port: 5432\\nlogging:\\n  level: INFO"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: File written successfully to C:\\Users\\treyd\\AppData\\Local\\MyApp\\config.yaml<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:config written to AppData | success\n"
        "ANSWER: Created the config file at `C:\\Users\\treyd\\AppData\\Local\\MyApp\\config.yaml`. Writing to `C:\\Program Files` requires administrator privileges, so I used the standard user config location (`AppData\\Local`) instead. The file contains your database and logging settings.<|im_end|>"),

    # 4331: git merge conflict
    _mt(4331, "Merge the feature branch into main",
        "<|im_start|>assistant\n"
        "THOUGHT: G:merge feature branch | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git merge feature/dag-retry"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Auto-merging sovereign_titan/agents/dag_executor.py\nCONFLICT (content): Merge conflict in sovereign_titan/agents/dag_executor.py\nAutomatic merge failed; fix conflicts and then commit the result.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:merge conflict in dag_executor.py | N:show the conflict markers | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && Select-String -Pattern \'<<<<<<<|=======|>>>>>>>\' sovereign_titan/agents/dag_executor.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: dag_executor.py:145:<<<<<<< HEAD\ndag_executor.py:148:=======\ndag_executor.py:153:>>>>>>> feature/dag-retry<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:conflict at lines 145-153 | N:show context to understand the conflict\n"
        "ANSWER: There's a **merge conflict** in `dag_executor.py` at lines 145-153. The conflict is between your current branch (HEAD) and the `feature/dag-retry` branch. I need to see the conflicting code to resolve it properly. Want me to:\n\n1. **Show the conflicting section** so you can decide which version to keep\n2. **Abort the merge** (`git merge --abort`) to go back to the previous state\n3. **Show both versions** side by side for comparison<|im_end|>"),

    # 4332: trying to install a package that doesn't exist
    _mt(4332, "Install the python-docx2txt package",
        "<|im_start|>assistant\n"
        "THOUGHT: G:install python-docx2txt | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install python-docx2txt"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Could not find a version that satisfies the requirement python-docx2txt\nERROR: No matching distribution found for python-docx2txt<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:package not found | H:wrong name | N:search PyPI for correct name | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip index versions docx2txt 2>$null; pip search docx2txt 2>$null; pip install docx2txt --dry-run 2>&1 | Select-Object -First 3"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Would install docx2txt-0.8<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:correct name is docx2txt not python-docx2txt | N:install it | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install docx2txt"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Successfully installed docx2txt-0.8<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:installed the correct package | success\n"
        "ANSWER: Installed **docx2txt 0.8**. The package name on PyPI is just `docx2txt`, not `python-docx2txt`. This is a common naming issue — many packages drop the `python-` prefix on PyPI.<|im_end|>"),

    # 4333: shell command output too long to parse
    _mt(4333, "Show me all the Python files in my project",
        "<|im_start|>assistant\n"
        "THOUGHT: G:list Python files | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && Get-ChildItem -Recurse -Filter *.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [Output truncated - 847 lines, showing first 100]\nMode                 LastWriteTime         Length Name\n----                 -------------         ------ ----\n-a----         3/5/2026   2:15 PM           4521 __init__.py\n-a----         3/5/2026   2:15 PM          12847 react.py\n...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:output truncated 847 files | H:too many to display raw | N:summarize by directory | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && Get-ChildItem -Recurse -Filter *.py | Group-Object DirectoryName | Select-Object @{N=\'Directory\';E={$_.Name -replace [regex]::Escape($(Get-Location).Path + \'\\\\\'), \'\'}}, Count | Sort-Object Count -Descending | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Directory                          Count\n---------                          -----\n.                                  68\nsovereign_titan\\agents             12\nsovereign_titan\\tools              19\ntests                              45\nsovereign_titan\\cognitive          8\n...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:grouped by directory | clear summary\n"
        "ANSWER: Your project has **847 Python files** across these directories:\n\n| Directory | Files |\n|---|---|\n| Root | 68 |\n| tests/ | 45 |\n| sovereign_titan/tools/ | 19 |\n| sovereign_titan/agents/ | 12 |\n| sovereign_titan/cognitive/ | 8 |\n| ... | more |\n\nWant me to list files in a specific directory?<|im_end|>"),

    # 4334: API rate limit with exponential backoff
    _mt(4334, "Get the latest 5 articles from HackerNews",
        "<|im_start|>assistant\n"
        "THOUGHT: G:HackerNews top articles | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://hacker-news.firebaseio.com/v0/topstories.json"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 429 Too Many Requests - Rate limit exceeded. Retry after 2 seconds.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:rate limited | H:429 retry after 2s | N:use alternative approach, scrape HN directly | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://news.ycombinator.com/"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Hacker News\n1. Show HN: AI-powered code review tool (github.com/acme) — 342 points\n2. The death of Moore's Law is greatly exaggerated (ieee.org) — 289 points\n3. PostgreSQL 17 performance benchmarks (percona.com) — 251 points\n4. Why we switched from Kubernetes to Nomad (blog.example.com) — 198 points\n5. A visual guide to WebAssembly (webassembly.guide) — 176 points<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:got top 5 from HN homepage | success via fallback\n"
        "ANSWER: **Top 5 Hacker News articles:**\n\n1. **Show HN: AI-powered code review tool** — 342 points\n2. **The death of Moore's Law is greatly exaggerated** — 289 points\n3. **PostgreSQL 17 performance benchmarks** — 251 points\n4. **Why we switched from Kubernetes to Nomad** — 198 points\n5. **A visual guide to WebAssembly** — 176 points\n\nThe API was rate-limited, so I fetched directly from the homepage instead. Want details on any article?<|im_end|>"),

    # 4335: attempting to modify a read-only git submodule
    _mt(4335, "Edit the README in the vendor library",
        "<|im_start|>assistant\n"
        "THOUGHT: G:edit vendor README | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\vendor\\\\llama-cpp\\\\README.md", "content": "# Llama.cpp\\nModified build for AMD HIP/ROCm support."}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: File written successfully.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:file written but this is a git submodule | H:changes in submodule create dirty state | N:warn user about submodule implications | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git status vendor/llama-cpp"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: modified:   vendor/llama-cpp (modified content)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:submodule now shows as modified | H:this won't be committed normally\n"
        "ANSWER: I edited the file, but **warning**: `vendor/llama-cpp` is a **git submodule**. Changes inside submodules:\n\n- Won't be included in the parent repo's commits\n- Will be lost if the submodule is updated (`git submodule update`)\n- Show as \"modified content\" in the parent repo's status\n\nIf you want persistent changes, you should either:\n1. **Fork the submodule** and point to your fork\n2. **Move the change** to a non-submodule location\n3. **Commit inside the submodule** and update the parent's reference\n\nWant me to revert the change?<|im_end|>"),

    # 4336: environment variable not expanded in command
    _mt(4336, "Create a backup of my project using the $BACKUP_DIR variable",
        "<|im_start|>assistant\n"
        "THOUGHT: G:backup using env var | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Copy-Item -Recurse C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign $BACKUP_DIR\\\\sovereign_backup"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Copy-Item : Cannot find path 'C:\\Users\\treyd\\\\sovereign_backup' because it does not exist.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:$BACKUP_DIR not expanded | H:env var might not be set | N:check if variable exists | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "echo \"BACKUP_DIR = $env:BACKUP_DIR\"; if (-not $env:BACKUP_DIR) { echo \'Variable not set\' }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: BACKUP_DIR = \nVariable not set<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:BACKUP_DIR not set | H:no backup location defined\n"
        "ANSWER: The `$BACKUP_DIR` environment variable is **not set** on your system, which is why the copy failed — the path resolved to nothing. Options:\n\n1. **Set the variable first**: `$env:BACKUP_DIR = 'D:\\Backups'`\n2. **Use a specific path**: Tell me where you want the backup saved\n3. **Use a default location**: I can back up to `C:\\Users\\treyd\\Backups\\`\n\nWhich would you prefer?<|im_end|>"),

    # 4337: wrong Python version for type hints
    _mt(4337, "Run my script that uses match-case statements",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run script with match-case | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\parser.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: File \"parser.py\", line 45\n    match command:\n          ^\nSyntaxError: invalid syntax<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:match-case syntax error | H:match-case requires Python 3.10+ | N:check Python version | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python --version"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Python 3.9.13<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Python 3.9 doesn't support match-case | H:structural pattern matching added in 3.10\n"
        "ANSWER: Your script uses `match`/`case` (structural pattern matching), which requires **Python 3.10+**, but you're running **Python 3.9.13**. Options:\n\n1. **Upgrade Python** to 3.10+ (recommended)\n2. **Rewrite** the match-case block as if/elif/else chains\n3. **Use a different Python** if you have 3.10+ installed elsewhere: `py -3.10 parser.py`\n\nWant me to check if you have a newer Python version installed?<|im_end|>"),

    # 4338: JSON key error in nested response
    _mt(4338, "Get my IP geolocation data",
        "<|im_start|>assistant\n"
        "THOUGHT: G:IP geolocation | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://ipapi.co/json/"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: {\"ip\":\"203.0.113.42\",\"version\":\"IPv4\",\"city\":\"Seattle\",\"region\":\"Washington\",\"country_name\":\"United States\",\"latitude\":47.6062,\"longitude\":-122.3321,\"timezone\":\"America/Los_Angeles\",\"org\":\"AS12345 Example ISP\"}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:got geolocation data | success\n"
        "ANSWER: **Your IP Geolocation:**\n\n| Field | Value |\n|---|---|\n| IP | 203.0.113.42 |\n| City | Seattle |\n| Region | Washington |\n| Country | United States |\n| Coordinates | 47.6062, -122.3321 |\n| Timezone | America/Los_Angeles |\n| ISP | Example ISP |<|im_end|>"),

    # 4339: git stash pop conflict
    _mt(4339, "Pop my stashed changes",
        "<|im_start|>assistant\n"
        "THOUGHT: G:pop git stash | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git stash pop"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Auto-merging sovereign_titan/agents/react.py\nCONFLICT (content): Merge conflict in sovereign_titan/agents/react.py\nThe stash entry is kept in case you need it again.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:stash pop conflict | H:current code diverged from stashed version | N:show conflict to user | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && Select-String -Pattern \'<<<<<<<|=======|>>>>>>>\' sovereign_titan/agents/react.py | Measure-Object | Select-Object -ExpandProperty Count"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 6<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:6 conflict markers = 2 conflict regions | H:stash preserved\n"
        "ANSWER: The stash pop produced **2 merge conflicts** in `react.py`. The stash is preserved (not dropped) in case you need it.\n\n**Options:**\n1. **Resolve manually** — I can show each conflict region so you can choose which version to keep\n2. **Keep current code** — `git checkout --ours sovereign_titan/agents/react.py`\n3. **Keep stashed code** — `git checkout --theirs sovereign_titan/agents/react.py`\n4. **Abort** — `git checkout -- sovereign_titan/agents/react.py` to discard all stash changes\n\nWant me to show the conflicting sections?<|im_end|>"),
]
