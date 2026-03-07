"""Round 5 — Error Recovery SFT Examples (Batch 23).

Nums 4440-4459 (20 examples).
Focus: API integration errors, config file mistakes, deployment failures, data parsing.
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

    # 4440: API returns 429 Too Many Requests
    _tc(4440, "Get the weather forecast for New York",
        "THOUGHT: G:weather forecast NYC | H:none | N:web search | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"New York City weather forecast today\"}\n"
        "OBSERVATION: Error 429: Too Many Requests. Rate limit exceeded. Retry after 30 seconds.\n"
        "THOUGHT: XX:web_search(rate limited 429) | FIX: wait briefly and use alternative approach\n"
        "ACTION: web_fetch\n"
        "ACTION_INPUT: {\"url\": \"https://wttr.in/New+York?format=3\", \"extract_text\": true}\n"
        "OBSERVATION: New York: ⛅ +45°F\n"
        "THOUGHT: got basic weather from wttr.in\n"
        "ANSWER: Current weather in New York: **Partly cloudy, 45°F (7°C)**. The main search API was rate limited, so I used an alternative weather service."),

    # 4441: YAML indentation error in config
    _tc(4441, "Deploy my Kubernetes app",
        "THOUGHT: G:deploy Kubernetes app | H:k8s manifests | N:kubectl apply | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"kubectl apply -f deployment.yaml\"}\n"
        "OBSERVATION: error: error parsing deployment.yaml: error converting YAML to JSON: yaml: line 15: did not find expected key\n"
        "THOUGHT: XX:shell(YAML parse error line 15 — indentation issue) | FIX: show the problematic area\n"
        "ACTION: file_read\n"
        "ACTION_INPUT: {\"path\": \"deployment.yaml\"}\n"
        "OBSERVATION: apiVersion: apps/v1\\nkind: Deployment\\nmetadata:\\n  name: myapp\\nspec:\\n  replicas: 3\\n  selector:\\n    matchLabels:\\n      app: myapp\\n  template:\\n    metadata:\\n      labels:\\n        app: myapp\\n    spec:\\n    containers:\\n      - name: myapp\\n        image: myapp:latest\\n"
        "THOUGHT: line 14-15: `containers` should be indented under `spec` (missing 2-space indent)\n"
        "ANSWER: Your `deployment.yaml` has an indentation error at line 14-15. The `containers` key needs to be indented under `spec`:\n\n**Wrong:**\n```yaml\n    spec:\n    containers:  # same level as spec\n```\n\n**Correct:**\n```yaml\n    spec:\n      containers:  # indented under spec\n```\n\nFix the indentation and run `kubectl apply -f deployment.yaml` again."),

    # 4442: pip install hash mismatch
    _tc(4442, "Install numpy",
        "THOUGHT: G:install numpy | H:pip | N:install | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip install numpy\"}\n"
        "OBSERVATION: ERROR: THESE PACKAGES DO NOT MATCH THE HASHES FROM THE REQUIREMENTS FILE.\nnumpy from https://files.pythonhosted.org/...\n    Expected sha256 abc123...\n         Got        def456...\n"
        "THOUGHT: XX:shell(hash mismatch — cached wheel is corrupted or pip cache stale) | FIX: clear cache and retry\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip cache purge && pip install numpy --no-cache-dir\"}\n"
        "OBSERVATION: Files removed: 145\nSuccessfully installed numpy-1.26.4\n"
        "THOUGHT: installed after clearing corrupted cache\n"
        "ANSWER: Installed numpy 1.26.4. The initial failure was a hash mismatch caused by a corrupted pip cache. Cleared the cache and reinstalled successfully."),

    # 4443: Docker container can't resolve DNS
    _tc(4443, "My Docker container can't reach the internet",
        "THOUGHT: G:Docker container DNS issue | H:Docker | N:diagnose networking | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker run --rm alpine nslookup google.com\"}\n"
        "OBSERVATION: ;; connection timed out; no servers could be reached\n"
        "THOUGHT: XX:shell(DNS resolution failing inside container) | FIX: try explicit DNS server\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker run --rm --dns 8.8.8.8 alpine nslookup google.com\"}\n"
        "OBSERVATION: Name:      google.com\nAddress 1: 142.250.80.46\n"
        "THOUGHT: works with explicit DNS — Docker's default DNS config is broken | fix daemon config\n"
        "ANSWER: Your Docker containers can't resolve DNS because Docker's default DNS configuration isn't working. Quick fix: I confirmed it works with explicit DNS (`--dns 8.8.8.8`).\n\nPermanent fix — add to Docker's `daemon.json`:\n```json\n{\n  \"dns\": [\"8.8.8.8\", \"1.1.1.1\"]\n}\n```\n\nThen restart Docker Desktop. This is commonly caused by corporate VPNs or custom network configurations that Docker can't auto-detect."),

    # 4444: git pull with divergent branches
    _tc(4444, "Pull the latest changes",
        "THOUGHT: G:git pull latest | H:git repo | N:pull | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git pull\"}\n"
        "OBSERVATION: hint: You have divergent branches and need to specify how to reconcile them.\nhint: You can do so by running one of the following commands sometime before\nhint: your next pull:\nhint:   git config pull.rebase false  # merge\nhint:   git config pull.rebase true   # rebase\nhint:   git config pull.ff only       # fast-forward only\nfatal: Need to specify how to reconcile divergent branches.\n"
        "THOUGHT: XX:shell(divergent branches — git won't auto-resolve) | FIX: rebase local commits on top of remote\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git pull --rebase\"}\n"
        "OBSERVATION: Successfully rebased and updated refs/heads/main.\n"
        "THOUGHT: rebased successfully\n"
        "ANSWER: Pulled and rebased your local commits on top of the remote changes. The initial error was because your local and remote branches had diverged. To avoid this message in the future, run: `git config --global pull.rebase true`"),

    # 4445: Python script fails with RecursionError
    _tc(4445, "Run my tree parsing script",
        "THOUGHT: G:run tree parsing script | H:Python | N:execute | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python parse_tree.py\"}\n"
        "OBSERVATION: RecursionError: maximum recursion depth exceeded in comparison\n"
        "THOUGHT: XX:shell(infinite recursion — likely missing base case or circular reference) | INFO: explain\n"
        "ANSWER: Your script hit Python's recursion limit (default: 1,000 frames). This usually means:\n\n1. **Missing base case** in a recursive function — the recursion never terminates\n2. **Circular data structure** — tree has cycles (child points back to parent)\n3. **Data too deep** — tree is deeper than 1,000 levels\n\nDebugging steps:\n- Add `print()` at the start of your recursive function to see what it's being called with\n- For deep but valid trees, increase the limit: `sys.setrecursionlimit(10000)`\n- Better solution: convert to iterative approach using an explicit stack\n\n```python\ndef traverse(root):\n    stack = [root]\n    while stack:\n        node = stack.pop()\n        process(node)\n        stack.extend(node.children)\n```"),

    # 4446: npm start fails with ENOSPC (inotify watches)
    _tc(4446, "Start my React dev server",
        "THOUGHT: G:start React dev server | H:React project | N:npm start | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"npm start\"}\n"
        "OBSERVATION: Error: ENOSPC: System limit for number of file watchers reached\n"
        "THOUGHT: XX:shell(inotify watch limit reached — too many files being watched) | FIX: increase limit\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"echo fs.inotify.max_user_watches=524288 | sudo tee -a /etc/sysctl.conf && sudo sysctl -p && npm start\"}\n"
        "OBSERVATION: fs.inotify.max_user_watches = 524288\nCompiled successfully!\nYou can now view myapp in the browser.\n"
        "THOUGHT: increased inotify limit and started successfully\n"
        "ANSWER: React dev server is running. The error was caused by the Linux inotify file watcher limit being too low (default ~8,192). I increased it to 524,288, which is enough for large projects with many files (node_modules can have thousands)."),

    # 4447: PostgreSQL connection refused
    _tc(4447, "Connect to my database and show the tables",
        "THOUGHT: G:list PostgreSQL tables | H:database | N:connect and query | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import psycopg2\\nconn = psycopg2.connect(host='localhost', port=5432, dbname='myapp', user='postgres', password='postgres')\\ncur = conn.cursor()\\ncur.execute(\\\"SELECT tablename FROM pg_tables WHERE schemaname='public'\\\")\\ntables = cur.fetchall()\\nconn.close()\\ntables\"}\n"
        "OBSERVATION: ConnectionRefusedError: [Errno 111] Connection refused\n"
        "THOUGHT: XX:code_execute(PostgreSQL not running on port 5432) | FIX: check if service is running\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Service postgresql* | Select-Object Name, Status | Format-Table\"}\n"
        "OBSERVATION: Name                Status\n----                ------\npostgresql-x64-15   Stopped\n"
        "THOUGHT: PostgreSQL service is stopped | start it\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Start-Service postgresql-x64-15\"}\n"
        "OBSERVATION: \n"
        "THOUGHT: service started — retry connection\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import psycopg2\\nconn = psycopg2.connect(host='localhost', port=5432, dbname='myapp', user='postgres', password='postgres')\\ncur = conn.cursor()\\ncur.execute(\\\"SELECT tablename FROM pg_tables WHERE schemaname='public'\\\")\\ntables = [t[0] for t in cur.fetchall()]\\nconn.close()\\ntables\"}\n"
        "OBSERVATION: ['users', 'orders', 'products', 'categories', 'reviews']\n"
        "ANSWER: Your database has 5 tables: `users`, `orders`, `products`, `categories`, `reviews`. PostgreSQL was stopped — I started the service first."),

    # 4448: Python import fails — relative import outside package
    _tc(4448, "Run my utils module",
        "THOUGHT: G:run utils module | H:Python | N:execute | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python utils/helpers.py\"}\n"
        "OBSERVATION: ImportError: attempted relative import with no known parent package\n"
        "THOUGHT: XX:shell(relative import in a module run directly) | INFO: explain fix\n"
        "ANSWER: You're running `utils/helpers.py` directly, but it uses relative imports (like `from . import config`). Relative imports only work when the file is part of a package.\n\n**Fixes:**\n\n1. **Run as module** (recommended):\n   ```bash\n   python -m utils.helpers\n   ```\n\n2. **Use absolute imports** in `helpers.py`:\n   ```python\n   # Instead of: from . import config\n   from utils import config\n   ```\n\n3. **Add a runner script** at the project root:\n   ```python\n   # run.py\n   from utils.helpers import main\n   main()\n   ```"),

    # 4449: Docker compose version mismatch
    _tc(4449, "Start the Docker stack",
        "THOUGHT: G:start Docker compose stack | H:docker-compose.yml | N:compose up | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker-compose up -d\"}\n"
        "OBSERVATION: ERROR: Version in \"./docker-compose.yml\" is unsupported. You might be seeing this error because you're using the wrong Compose file version. Either specify a supported version (e.g \"2.2\" or \"3.3\") and place your service definitions under the `services` key, or omit the `version` key.\n"
        "THOUGHT: XX:shell(old compose file version) | FIX: use newer `docker compose` (v2) which ignores version key\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker compose up -d\"}\n"
        "OBSERVATION: [+] Running 3/3\n ✔ Container redis    Started\n ✔ Container postgres  Started\n ✔ Container app       Started\n"
        "THOUGHT: works with `docker compose` (v2) which ignores the version key\n"
        "ANSWER: Docker stack is running (3 containers). The error was because `docker-compose` (v1) doesn't support the version in your compose file. I used `docker compose` (v2, built into Docker Desktop) which handles it correctly. You can also remove the `version:` key from your docker-compose.yml as it's obsolete in Compose v2."),

    # 4450: git stash pop conflict
    _tc(4450, "Apply my stashed changes",
        "THOUGHT: G:apply git stash | H:git stash | N:stash pop | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git stash pop\"}\n"
        "OBSERVATION: Auto-merging src/app.py\nCONFLICT (content): Merge conflict in src/app.py\nThe stash entry is kept in case you need it again.\n"
        "THOUGHT: XX:shell(conflict applying stash — file changed since stash was created) | INFO: explain resolution\n"
        "ANSWER: Your stash has a conflict with current changes in `src/app.py`. The stash was preserved (not dropped) so you won't lose anything.\n\nTo resolve:\n1. Open `src/app.py` and look for conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`)\n2. Choose which version to keep (or merge both)\n3. Stage the resolved file: `git add src/app.py`\n4. Drop the stash: `git stash drop`\n\nOr to abort and try a different approach: `git checkout -- src/app.py` (discards the stash application)."),

    # 4451: Python UnicodeDecodeError reading file
    _tc(4451, "Read the data from my CSV file",
        "THOUGHT: G:read CSV data | H:CSV file | N:file read | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import pandas as pd\\ndf = pd.read_csv('export.csv')\\ndf.head()\"}\n"
        "OBSERVATION: UnicodeDecodeError: 'utf-8' codec can't decode byte 0xe9 in position 142: invalid continuation byte\n"
        "THOUGHT: XX:code_execute(non-UTF-8 encoding — likely Latin-1 or cp1252) | FIX: detect encoding\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import chardet\\nwith open('export.csv', 'rb') as f:\\n    raw = f.read(10000)\\ndetected = chardet.detect(raw)\\ndetected\"}\n"
        "OBSERVATION: {'encoding': 'ISO-8859-1', 'confidence': 0.92, 'language': 'French'}\n"
        "THOUGHT: ISO-8859-1 (Latin-1) encoding — re-read with correct encoding\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import pandas as pd\\ndf = pd.read_csv('export.csv', encoding='ISO-8859-1')\\nf'Loaded {len(df)} rows, {len(df.columns)} columns: {list(df.columns)}'\"}\n"
        "OBSERVATION: Loaded 5420 rows, 8 columns: ['id', 'nom', 'prénom', 'email', 'ville', 'département', 'créé_le', 'statut']\n"
        "ANSWER: Read **5,420 rows** with 8 columns from `export.csv`. The file uses ISO-8859-1 encoding (French text with accented characters like é, ê, ô). Columns: id, nom, prénom, email, ville, département, créé_le, statut."),

    # 4452: webpack build fails — module not found
    _tc(4452, "Build the frontend",
        "THOUGHT: G:build frontend | H:webpack project | N:build | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"npm run build\"}\n"
        "OBSERVATION: Module not found: Error: Can't resolve '@/components/Header' in '/project/src/pages'\n"
        "THOUGHT: XX:shell(path alias @/ not resolving — missing webpack/tsconfig alias config) | FIX: check config\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"cat webpack.config.js | grep -A5 'alias'\"}\n"
        "OBSERVATION: (no output)\n"
        "THOUGHT: no alias configured in webpack — need to add resolve alias\n"
        "ANSWER: Build failed because the `@/` path alias isn't configured in webpack. Your code uses `import Header from '@/components/Header'` but webpack doesn't know what `@` maps to.\n\nAdd to `webpack.config.js`:\n```javascript\nconst path = require('path');\n\nmodule.exports = {\n  resolve: {\n    alias: {\n      '@': path.resolve(__dirname, 'src'),\n    },\n  },\n  // ... rest of config\n};\n```\n\nIf using TypeScript, also add to `tsconfig.json`:\n```json\n\"compilerOptions\": {\n  \"paths\": { \"@/*\": [\"src/*\"] }\n}\n```"),

    # 4453: SSH connection timeout
    _tc(4453, "SSH into my server at 192.168.1.100",
        "THOUGHT: G:SSH to 192.168.1.100 | H:SSH | N:connect | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"ssh -o ConnectTimeout=10 user@192.168.1.100\"}\n"
        "OBSERVATION: ssh: connect to host 192.168.1.100 port 22: Connection timed out\n"
        "THOUGHT: XX:shell(SSH connection timeout) | FIX: check if host is reachable\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Test-Connection 192.168.1.100 -Count 2\"}\n"
        "OBSERVATION: Ping request to 192.168.1.100 timed out.\nPing request to 192.168.1.100 timed out.\n"
        "THOUGHT: host is completely unreachable — not just SSH\n"
        "ANSWER: Cannot connect to 192.168.1.100 — the host is **completely unreachable** (ping also fails). Possible causes:\n\n1. **Server is powered off** or disconnected from the network\n2. **Wrong IP address** — the server may have a different IP (check your DHCP leases)\n3. **Firewall blocking** — the server's firewall may be blocking all inbound traffic\n4. **Network segment** — you may be on a different subnet/VLAN\n\nCheck: Is the server powered on? Has its IP changed? Are you on the same network?"),

    # 4454: Python ModuleNotFoundError after pip install
    _tc(4454, "I installed requests but Python can't find it",
        "THOUGHT: G:requests installed but not found | H:Python | N:diagnose import | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip show requests && python -c \\\"import requests; print(requests.__file__)\\\"\"}\n"
        "OBSERVATION: Name: requests\nVersion: 2.31.0\nLocation: C:\\Users\\treyd\\AppData\\Local\\Programs\\Python\\Python312\\Lib\\site-packages\n---\nTraceback (most recent call last):\n  File \"<string>\", line 1, in <module>\nModuleNotFoundError: No module named 'requests'\n"
        "THOUGHT: pip installed to Python 3.12 but `python` command runs different version | check\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip --version && python --version\"}\n"
        "OBSERVATION: pip 24.0 from C:\\Users\\treyd\\AppData\\Local\\Programs\\Python\\Python312\\lib\\site-packages (python 3.12)\npython 3.11.7\n"
        "THOUGHT: pip is for 3.12 but python is 3.11 — version mismatch\n"
        "ANSWER: The issue is a **Python version mismatch**: `pip` installed `requests` into Python 3.12, but your `python` command runs Python 3.11.\n\nFix — install for the correct Python:\n```bash\npython -m pip install requests\n```\n\nThis ensures pip installs into the same Python that `python` points to. Always use `python -m pip` instead of bare `pip` to avoid this mismatch."),

    # 4455: Terraform plan fails — provider version constraint
    _tc(4455, "Run terraform plan for my infrastructure",
        "THOUGHT: G:terraform plan | H:Terraform config | N:plan | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"terraform plan\"}\n"
        "OBSERVATION: Error: Failed to query available provider packages\n\nCould not retrieve the list of available versions for provider hashicorp/aws:\nlocked provider registry.terraform.io/hashicorp/aws 4.67.0 does not match\nconfigured version constraint ~> 5.0.\n"
        "THOUGHT: XX:shell(provider version mismatch — lock file has 4.67 but config requires ~> 5.0) | FIX: upgrade lock file\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"terraform init -upgrade\"}\n"
        "OBSERVATION: Initializing provider plugins...\n- Finding hashicorp/aws versions matching \"~> 5.0\"...\n- Installing hashicorp/aws v5.40.0...\n- Installed hashicorp/aws v5.40.0\n\nTerraform has been successfully initialized!\n"
        "THOUGHT: provider upgraded — now run plan\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"terraform plan\"}\n"
        "OBSERVATION: Plan: 3 to add, 1 to change, 0 to destroy.\n"
        "ANSWER: Terraform plan completed: **3 resources to add, 1 to change, 0 to destroy**. The initial error was because `.terraform.lock.hcl` had AWS provider v4.67 locked, but your config requires v5.0+. I ran `terraform init -upgrade` to update to v5.40.0."),

    # 4456: Python typing error with Optional
    _tc(4456, "Run my type checker on the project",
        "THOUGHT: G:run type checker | H:Python project | N:mypy | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"mypy src/ --strict\"}\n"
        "OBSERVATION: src/models.py:25: error: Incompatible return type (got \"Optional[User]\", expected \"User\")  [return-value]\nsrc/models.py:42: error: Item \"None\" of \"Optional[str]\" has no attribute \"strip\"  [union-attr]\nsrc/api.py:18: error: Argument 1 to \"process\" has incompatible type \"str | None\"; expected \"str\"  [arg-type]\nFound 3 errors in 2 files (checked 12 source files)\n"
        "THOUGHT: XX:shell(3 mypy strict errors — Optional handling) | INFO: explain fix patterns\n"
        "ANSWER: Mypy found 3 type errors related to `Optional` handling:\n\n**1. `models.py:25`** — Function might return `None` but return type says `User`:\n```python\ndef get_user(id: int) -> User:  # Should be -> Optional[User] or User | None\n```\n\n**2. `models.py:42`** — Calling `.strip()` on possibly-None value:\n```python\n# Fix with guard:\nif name is not None:\n    name.strip()\n# Or: name.strip() if name else None\n```\n\n**3. `api.py:18`** — Passing `Optional[str]` where `str` is expected:\n```python\n# Fix with assertion or default:\nvalue = get_value() or \"default\"\nprocess(value)  # Now guaranteed to be str\n```"),

    # 4457: Docker volume mount permission denied
    _tc(4457, "Mount my local directory into the Docker container",
        "THOUGHT: G:Docker volume mount | H:Docker | N:bind mount | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker run -v $(pwd)/data:/app/data myapp\"}\n"
        "OBSERVATION: Error response from daemon: Mounts denied:\nThe path /c/Users/treyd/projects/data is not shared from the host and is not known to Docker.\nYou can configure shared paths from Docker -> Settings -> Resources -> File Sharing.\n"
        "THOUGHT: XX:shell(Docker Desktop file sharing not configured for this path) | INFO: explain fix\n"
        "ANSWER: Docker Desktop on Windows doesn't have access to this directory. Fix options:\n\n1. **Docker Desktop Settings** → Resources → File Sharing → Add `C:\\Users\\treyd\\projects`\n2. **Use WSL 2 backend** (recommended) — Docker Desktop with WSL 2 has full filesystem access without manual sharing\n3. **Use a named volume** instead of bind mount:\n   ```bash\n   docker volume create mydata\n   docker run -v mydata:/app/data myapp\n   ```"),

    # 4458: git submodule update fails
    _tc(4458, "Update the git submodules in this project",
        "THOUGHT: G:update git submodules | H:git repo with submodules | N:submodule update | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git submodule update --init --recursive\"}\n"
        "OBSERVATION: Cloning into 'vendor/libcrypto'...\nfatal: could not read Username for 'https://github.com': terminal prompts disabled\nfatal: clone of 'https://github.com/private-org/libcrypto.git' into submodule path 'vendor/libcrypto' failed\n"
        "THOUGHT: XX:shell(private repo submodule — no auth for HTTPS clone) | FIX: try SSH or configure credential helper\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git config --global url.'git@github.com:'.insteadOf 'https://github.com/' && git submodule update --init --recursive\"}\n"
        "OBSERVATION: Cloning into 'vendor/libcrypto'...\nSubmodule path 'vendor/libcrypto': checked out 'a3f2b8c'\n"
        "THOUGHT: worked by redirecting HTTPS to SSH (which uses SSH key auth)\n"
        "ANSWER: Submodules updated. The `vendor/libcrypto` submodule is a private repo that failed with HTTPS authentication. I configured git to use SSH (`git@github.com:`) instead of HTTPS for GitHub repos, which uses your SSH key for authentication."),

    # 4459: React build fails — process is not defined
    _tc(4459, "My React app crashes with 'process is not defined'",
        "THOUGHT: G:React process not defined error | H:React app | N:diagnose | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"grep -rn 'process.env' src/ --include='*.{js,jsx,ts,tsx}' | head -5\"}\n"
        "OBSERVATION: src/config.ts:3:const API_URL = process.env.REACT_APP_API_URL;\nsrc/config.ts:4:const DEBUG = process.env.NODE_ENV === 'development';\nsrc/utils/logger.ts:8:if (process.env.NODE_ENV !== 'production') {\n"
        "THOUGHT: using process.env — this works with CRA/webpack (DefinePlugin) but fails with Vite\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"cat package.json | grep -E 'vite|react-scripts'\"}\n"
        "OBSERVATION:     \"vite\": \"^5.2.0\",\n"
        "THOUGHT: confirmed Vite — doesn't inject process.env like webpack/CRA\n"
        "ANSWER: Your React app uses **Vite**, which doesn't provide `process.env` like Create React App does.\n\n**Fix** — replace all `process.env` references with Vite's `import.meta.env`:\n\n```typescript\n// Before (CRA/webpack):\nconst API_URL = process.env.REACT_APP_API_URL;\nconst DEBUG = process.env.NODE_ENV === 'development';\n\n// After (Vite):\nconst API_URL = import.meta.env.VITE_API_URL;\nconst DEBUG = import.meta.env.DEV;\n```\n\nNote: Vite env variables must be prefixed with `VITE_` (not `REACT_APP_`). Rename them in your `.env` file too."),
]
