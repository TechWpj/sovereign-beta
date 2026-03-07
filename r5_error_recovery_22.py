"""Round 5 — Error Recovery SFT Examples (Batch 22).

Nums 4420-4439 (20 examples).
Focus: cloud service errors, build failures, networking edge cases, encoding problems.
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

    # 4420: npm install EACCES permission error
    _tc(4420, "Install tailwindcss globally",
        "THOUGHT: G:install tailwindcss globally | H:npm | N:global install | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"npm install -g tailwindcss\"}\n"
        "OBSERVATION: npm ERR! code EACCES\nnpm ERR! syscall mkdir\nnpm ERR! path /usr/local/lib/node_modules/tailwindcss\nnpm ERR! errno -13\n"
        "THOUGHT: XX:shell(EACCES permission denied on global npm) | FIX: use npx or fix npm prefix\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"npm config set prefix \\\"$HOME/.npm-global\\\" && export PATH=\\\"$HOME/.npm-global/bin:$PATH\\\" && npm install -g tailwindcss\"}\n"
        "OBSERVATION: added 1 package in 4s\n"
        "THOUGHT: installed after fixing npm global prefix\n"
        "ANSWER: Tailwind CSS is installed globally. I fixed the EACCES permission error by setting npm's global prefix to `~/.npm-global`. Add `export PATH=\"$HOME/.npm-global/bin:$PATH\"` to your shell profile to make it permanent."),

    # 4421: git fetch fails with shallow clone
    _tc(4421, "Fetch all branches from upstream",
        "THOUGHT: G:fetch all upstream branches | H:git repo | N:fetch | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git fetch --all\"}\n"
        "OBSERVATION: error: RPC failed; curl 56 GnuTLS recv error (-9): Error decoding the received TLS packet.\nfatal: the remote end hung up unexpectedly\nfatal: early EOF\n"
        "THOUGHT: XX:shell(shallow clone + large fetch TLS failure) | FIX: unshallow first, increase buffer\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git config http.postBuffer 524288000 && git fetch --unshallow && git fetch --all\"}\n"
        "OBSERVATION: From https://github.com/org/repo\n * [new branch]      dev -> origin/dev\n * [new branch]      staging -> origin/staging\n"
        "THOUGHT: fetch succeeded after increasing post buffer and unshallowing\n"
        "ANSWER: All branches fetched successfully. The initial failure was because this was a shallow clone with a large history — I increased the HTTP post buffer to 500MB and unshallowed the repo first."),

    # 4422: Docker build context too large
    _tc(4422, "Build my Docker image for the ML project",
        "THOUGHT: G:build Docker image | H:Dockerfile in ML project | N:docker build | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker build -t ml-project .\"}\n"
        "OBSERVATION: Sending build context to Docker daemon  14.8GB\n... hangs for 5 minutes ...\nError response from daemon: unexpected EOF\n"
        "THOUGHT: XX:shell(build context 14.8GB — dataset/model files included) | FIX: check .dockerignore\n"
        "ACTION: file_read\n"
        "ACTION_INPUT: {\"path\": \".dockerignore\"}\n"
        "OBSERVATION: Error: File not found: .dockerignore\n"
        "THOUGHT: no .dockerignore — large data files being sent to daemon | create one\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \".dockerignore\", \"content\": \"data/\\nmodels/\\n*.h5\\n*.pt\\n*.onnx\\n*.safetensors\\n__pycache__/\\n.git/\\n*.egg-info/\\nvenv/\\n.env\\nwandb/\\nruns/\\ncheckpoints/\"}\n"
        "OBSERVATION: File written: .dockerignore (127 bytes)\n"
        "THOUGHT: now rebuild with smaller context\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker build -t ml-project .\"}\n"
        "OBSERVATION: Sending build context to Docker daemon  42.3MB\nSuccessfully built a8f3e2c1d0b9\nSuccessfully tagged ml-project:latest\n"
        "ANSWER: Docker image built successfully! The first attempt failed because 14.8GB of data/model files were being sent to the Docker daemon. I created a `.dockerignore` to exclude `data/`, `models/`, checkpoint files, and other non-essential directories, reducing the build context to 42MB."),

    # 4423: Python import fails due to circular dependency
    _tc(4423, "Run my Flask app",
        "THOUGHT: G:run Flask app | H:Flask project | N:execute | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python app.py\"}\n"
        "OBSERVATION: ImportError: cannot import name 'db' from partially initialized module 'models' (most likely due to a circular import) (/project/models/__init__.py)\n"
        "THOUGHT: XX:shell(circular import between app and models) | FIX: check import chain\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"head -20 app.py && echo '---' && head -20 models/__init__.py\"}\n"
        "OBSERVATION: from flask import Flask\nfrom models import db, User\n\napp = Flask(__name__)\n---\nfrom app import app\ndb = SQLAlchemy(app)\nclass User(db.Model): ...\n"
        "THOUGHT: classic circular import: app imports models, models imports app | FIX: use app factory pattern or lazy import\n"
        "ANSWER: Your Flask app has a circular import: `app.py` imports `db` from `models`, but `models/__init__.py` imports `app` from `app.py`. Fix this with the application factory pattern:\n\n1. Create `extensions.py` with `db = SQLAlchemy()` (no app binding)\n2. In `app.py`, use `db.init_app(app)` inside a `create_app()` factory\n3. In `models/`, import `db` from `extensions` instead of `app`\n\nThis breaks the circular dependency."),

    # 4424: webpack build fails with out of memory
    _tc(4424, "Build the frontend for production",
        "THOUGHT: G:production frontend build | H:webpack/React project | N:build | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"npm run build\"}\n"
        "OBSERVATION: FATAL ERROR: Ineffective mark-compacts near heap limit Allocation failed - JavaScript heap out of memory\n"
        "THOUGHT: XX:shell(Node.js OOM during webpack build) | FIX: increase Node memory limit\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$env:NODE_OPTIONS='--max-old-space-size=8192'; npm run build\"}\n"
        "OBSERVATION: webpack 5.91.0 compiled successfully in 45230 ms\nBuild completed. Output in dist/\n"
        "THOUGHT: build succeeded with 8GB heap\n"
        "ANSWER: Production build completed. Webpack ran out of memory with the default Node.js heap limit (~1.7GB). I increased it to 8GB with `NODE_OPTIONS='--max-old-space-size=8192'`. To make this permanent, add it to your build script in `package.json`."),

    # 4425: pip install fails with Rust compiler required
    _tc(4425, "Install the cryptography package",
        "THOUGHT: G:install cryptography | H:pip | N:install | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip install cryptography\"}\n"
        "OBSERVATION: error: can't find Rust compiler\n\nnote: if you are using an outdated pip, it is possible a prebuilt wheel is available for this package but pip is not able to install from it.\n"
        "THOUGHT: XX:shell(no Rust compiler, pip too old for wheel) | FIX: upgrade pip first for prebuilt wheel\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip install --upgrade pip && pip install cryptography\"}\n"
        "OBSERVATION: Successfully installed pip-24.0\nSuccessfully installed cryptography-42.0.5\n"
        "THOUGHT: upgrading pip allowed it to find the prebuilt wheel\n"
        "ANSWER: Installed `cryptography` 42.0.5 successfully. The initial failure was because your pip was too old to find prebuilt wheels, so it tried to compile from source (which requires Rust). Upgrading pip first solved the issue."),

    # 4426: git push rejected — branch protection
    _tc(4426, "Push my changes to the main branch",
        "THOUGHT: G:push to main | H:git commits | N:push | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git push origin main\"}\n"
        "OBSERVATION: remote: error: GH006: Protected branch update failed for refs/heads/main.\nremote: error: Required status check \"ci/tests\" is expected.\nremote: error: At least 1 approving review is required by reviewers with write access.\n! [remote rejected] main -> main (protected branch hook declined)\n"
        "THOUGHT: XX:shell(branch protection — requires CI pass + review) | INFO: need PR workflow\n"
        "ANSWER: Cannot push directly to `main` — it has branch protection rules requiring:\n\n1. **CI status check** (`ci/tests`) must pass\n2. **At least 1 approving review** from a reviewer with write access\n\nCreate a pull request instead:\n```bash\ngit checkout -b feature/your-changes\ngit push origin feature/your-changes\ngh pr create --title \"Your changes\" --body \"Description\"\n```"),

    # 4427: Python SSL certificate verify failed
    _tc(4427, "Search for Python async best practices",
        "THOUGHT: G:Python async best practices | H:none | N:web search | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"Python async await best practices 2024\"}\n"
        "OBSERVATION: Error: SSL: CERTIFICATE_VERIFY_FAILED - unable to get local issuer certificate\n"
        "THOUGHT: XX:web_search(SSL cert verification failed — corporate proxy or missing certs) | FIX: try with certifi\n"
        "ANSWER: I'm unable to perform a web search right now due to an SSL certificate verification error. This typically happens when:\n\n1. **Corporate proxy** is intercepting HTTPS traffic with its own certificate\n2. **Missing root certificates** — run `pip install --upgrade certifi`\n3. **Outdated CA bundle** — update your system certificates\n\nFor Python async best practices, key principles are:\n- Use `asyncio.gather()` for concurrent tasks\n- Avoid mixing sync and async code (use `asyncio.to_thread()` for blocking calls)\n- Use `async with` for resource management\n- Prefer `asyncio.TaskGroup` (Python 3.11+) over raw `create_task()`\n- Handle cancellation with `try/except asyncio.CancelledError`"),

    # 4428: cargo build fails with linker error
    _tc(4428, "Build this Rust project",
        "THOUGHT: G:build Rust project | H:Cargo.toml | N:cargo build | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"cargo build\"}\n"
        "OBSERVATION: error: linker `link.exe` not found\n  = note: program not found\nnote: the msvc targets depend on the msvc linker but `link.exe` was not found\n"
        "THOUGHT: XX:shell(MSVC linker not found — need Visual Studio Build Tools) | INFO: tell user\n"
        "ANSWER: The Rust build failed because the MSVC linker (`link.exe`) is not installed. On Windows, Rust's default target (`x86_64-pc-windows-msvc`) requires Visual Studio Build Tools. Options:\n\n1. **Install Build Tools**: Download \"Build Tools for Visual Studio\" from visualstudio.microsoft.com, select \"Desktop development with C++\"\n2. **Use GNU target instead**:\n   ```bash\n   rustup target add x86_64-pc-windows-gnu\n   rustup default stable-x86_64-pc-windows-gnu\n   cargo build\n   ```\n\nOption 1 is recommended for best Windows compatibility."),

    # 4429: docker-compose env variable not interpolated
    _mt(4429, "Start the dev environment with docker compose",
        "<|im_start|>assistant\n"
        "THOUGHT: G:start dev docker compose | H:docker-compose.yml | N:compose up | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker compose up -d\"}\n"
        "OBSERVATION: WARN[0000] The \"DB_PASSWORD\" variable is not set. Defaulting to a blank string.\nWARN[0000] The \"REDIS_URL\" variable is not set. Defaulting to a blank string.\nCreating db_1 ... done\nCreating redis_1 ... done\nCreating app_1 ... done\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: containers started but env vars not set — check for .env file\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"ls .env .env.example 2>/dev/null\"}\n"
        "OBSERVATION: .env.example\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: .env.example exists but no .env — need to create from template\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker compose down && cp .env.example .env\"}\n"
        "OBSERVATION: Stopping app_1 ... done\nStopping redis_1 ... done\nStopping db_1 ... done\n"
        "THOUGHT: stopped containers, created .env from example | now restart\n"
        "ANSWER: The dev environment started but with missing environment variables (`DB_PASSWORD`, `REDIS_URL` were blank). I found `.env.example` but no `.env` file. I've:\n\n1. Stopped the containers\n2. Copied `.env.example` to `.env`\n\nPlease edit `.env` with your actual values, then run `docker compose up -d` to restart.\n"
        "<|im_end|>"),

    # 4430: pytest collection error from conftest
    _tc(4430, "Run the test suite",
        "THOUGHT: G:run tests | H:pytest | N:execute tests | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pytest tests/ -x -q\"}\n"
        "OBSERVATION: ERROR collecting tests/conftest.py\nE   ModuleNotFoundError: No module named 'myapp.config'\nE   During collection of conftest.py\n"
        "THOUGHT: XX:shell(conftest.py can't import myapp.config — package not installed in dev mode) | FIX: pip install -e .\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip install -e . && pytest tests/ -x -q\"}\n"
        "OBSERVATION: Installing collected packages: myapp\n  Running setup.py develop for myapp\nSuccessfully installed myapp-0.1.0\n\n42 passed in 8.3s\n"
        "THOUGHT: tests pass after installing package in editable mode\n"
        "ANSWER: All 42 tests pass. The initial error was because `myapp` wasn't installed in the virtual environment, so `conftest.py` couldn't import `myapp.config`. I installed it in editable mode (`pip install -e .`) so imports resolve correctly."),

    # 4431: ffmpeg command fails with codec error
    _tc(4431, "Convert this video to MP4",
        "THOUGHT: G:convert video to MP4 | H:video file | N:ffmpeg | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"ffmpeg -i input.mkv -c copy output.mp4\"}\n"
        "OBSERVATION: [mp4 @ 0x55e4a3c] Could not find tag for codec vp9 in stream #0, codec not currently supported in container\nCould not write header for output file #0\n"
        "THOUGHT: XX:shell(VP9 codec not supported in MP4 container — need to re-encode) | FIX: transcode to H.264\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"ffmpeg -i input.mkv -c:v libx264 -preset medium -crf 23 -c:a aac -b:a 192k output.mp4\"}\n"
        "OBSERVATION: frame=14400 fps=120 ... speed=5.0x\nvideo:245MB audio:32MB\n"
        "THOUGHT: conversion completed with H.264 encoding\n"
        "ANSWER: Video converted to MP4 (277MB). The initial attempt to copy the stream failed because the VP9 codec (from MKV) isn't supported in MP4 containers. I re-encoded using H.264 (libx264) with CRF 23 (good quality/size balance) and AAC audio at 192kbps."),

    # 4432: SQL query returns unexpected empty result
    _mt(4432, "How many orders were placed last month?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:count orders last month | H:database | N:SQL query | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import sqlite3\\nconn = sqlite3.connect('app.db')\\ncur = conn.cursor()\\ncur.execute(\\\"SELECT COUNT(*) FROM orders WHERE created_at >= '2024-02-01' AND created_at < '2024-03-01'\\\")\\nresult = cur.fetchone()[0]\\nconn.close()\\nresult\"}\n"
        "OBSERVATION: 0\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: 0 orders seems wrong — check date format in DB\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import sqlite3\\nconn = sqlite3.connect('app.db')\\ncur = conn.cursor()\\ncur.execute(\\\"SELECT created_at FROM orders LIMIT 5\\\")\\nresults = cur.fetchall()\\nconn.close()\\nresults\"}\n"
        "OBSERVATION: [('1709312400',), ('1709398800',), ('1709485200',), ('1709571600',), ('1709658000',)]\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: dates stored as Unix timestamps, not ISO strings — fix query\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import sqlite3, time\\nfrom datetime import datetime\\nstart = int(datetime(2024, 2, 1).timestamp())\\nend = int(datetime(2024, 3, 1).timestamp())\\nconn = sqlite3.connect('app.db')\\ncur = conn.cursor()\\ncur.execute(f\\\"SELECT COUNT(*) FROM orders WHERE created_at >= {start} AND created_at < {end}\\\")\\nresult = cur.fetchone()[0]\\nconn.close()\\nresult\"}\n"
        "OBSERVATION: 1847\n"
        "ANSWER: **1,847 orders** were placed in February 2024. The initial query returned 0 because dates in the database are stored as Unix timestamps (integers), not ISO date strings.\n"
        "<|im_end|>"),

    # 4433: Python dataclass field mutable default
    _tc(4433, "Run my data processing script",
        "THOUGHT: G:run data processing | H:Python script | N:execute | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python process_data.py\"}\n"
        "OBSERVATION: ValueError: mutable default <class 'list'> for field tags is not allowed: use default_factory\n"
        "THOUGHT: XX:shell(dataclass has mutable default list) | FIX: show correct usage\n"
        "ANSWER: Your script has a dataclass with a mutable default value. Python dataclasses don't allow mutable defaults (like `list`, `dict`) directly because they'd be shared across all instances.\n\n**Fix** — change:\n```python\n@dataclass\nclass Item:\n    tags: list = []  # WRONG\n```\nTo:\n```python\nfrom dataclasses import dataclass, field\n\n@dataclass\nclass Item:\n    tags: list = field(default_factory=list)  # CORRECT\n```\n\nThen run again."),

    # 4434: sed command fails on macOS (BSD vs GNU)
    _tc(4434, "Replace all occurrences of 'localhost' with '0.0.0.0' in config files",
        "THOUGHT: G:replace localhost with 0.0.0.0 | H:config files | N:find and replace | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"find . -name '*.conf' -exec sed -i 's/localhost/0.0.0.0/g' {} +\"}\n"
        "OBSERVATION: sed: 1: \"./nginx.conf\": invalid command code .\n"
        "THOUGHT: XX:shell(BSD sed on macOS requires -i '' not -i) | FIX: use correct BSD syntax\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"find . -name '*.conf' -exec sed -i '' 's/localhost/0.0.0.0/g' {} +\"}\n"
        "OBSERVATION: \n"
        "THOUGHT: replacements made silently — verify\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"grep -r '0.0.0.0' *.conf\"}\n"
        "OBSERVATION: nginx.conf:    listen 0.0.0.0:8080;\napp.conf:    host = 0.0.0.0\nredis.conf:bind 0.0.0.0\n"
        "THOUGHT: confirmed replacements in 3 files\n"
        "ANSWER: Replaced `localhost` with `0.0.0.0` in 3 config files: `nginx.conf`, `app.conf`, and `redis.conf`. The first attempt failed because macOS uses BSD `sed`, which requires `-i ''` (empty extension) instead of GNU `sed`'s `-i` without an argument."),

    # 4435: conda environment solve conflict
    _tc(4435, "Create a conda environment with PyTorch and TensorFlow",
        "THOUGHT: G:conda env with PyTorch + TensorFlow | H:conda | N:create env | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"conda create -n ml-env python=3.11 pytorch tensorflow -y\"}\n"
        "OBSERVATION: Solving environment: failed\n\nResolvePackageNotFound:\n  - tensorflow\n\nPackagesNotFoundError: The following packages are not available from current channels:\n  - tensorflow\n"
        "THOUGHT: XX:shell(TensorFlow not in default conda channel) | FIX: use pip for TF inside conda env\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"conda create -n ml-env python=3.11 pytorch cpuonly -c pytorch -y && conda run -n ml-env pip install tensorflow\"}\n"
        "OBSERVATION: Downloading and Extracting Packages\nPreparing transaction: done\nExecuting transaction: done\nSuccessfully installed tensorflow-2.16.1\n"
        "THOUGHT: environment created with both frameworks\n"
        "ANSWER: Created conda environment `ml-env` with both PyTorch and TensorFlow. TensorFlow isn't available in conda's default channels, so I installed PyTorch via conda and TensorFlow via pip inside the environment. Activate with `conda activate ml-env`."),

    # 4436: tar extraction fails with path traversal protection
    _tc(4436, "Extract this archive",
        "THOUGHT: G:extract archive | H:tar file | N:extract | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"tar xzf backup.tar.gz\"}\n"
        "OBSERVATION: tar: Removing leading `../../' from member names\ntar: Exiting with failure status due to previous errors\n"
        "THOUGHT: XX:shell(archive contains path traversal ../../ — potentially malicious) | FIX: extract safely to temp dir\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"mkdir -p /tmp/safe-extract && tar xzf backup.tar.gz -C /tmp/safe-extract --strip-components=3 && ls /tmp/safe-extract/\"}\n"
        "OBSERVATION: config.json\ndata.csv\nREADME.md\nscripts/\n"
        "THOUGHT: safely extracted by stripping path components\n"
        "ANSWER: The archive contained path traversal sequences (`../../`) which could overwrite files outside the target directory. I safely extracted it to `/tmp/safe-extract/` using `--strip-components=3` to remove the dangerous path prefix. Contents: `config.json`, `data.csv`, `README.md`, and `scripts/`. Please review before moving to your desired location."),

    # 4437: Python requests timeout with large download
    _tc(4437, "Download this 2GB dataset file",
        "THOUGHT: G:download 2GB dataset | H:URL | N:download large file | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -c \\\"import requests; r = requests.get('https://data.example.com/dataset.zip'); open('dataset.zip','wb').write(r.content)\\\"\"}\n"
        "OBSERVATION: MemoryError: unable to allocate 2.1 GiB\n"
        "THOUGHT: XX:shell(loading 2GB into memory at once) | FIX: use streaming download\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"curl -L -o dataset.zip --progress-bar https://data.example.com/dataset.zip\"}\n"
        "OBSERVATION: ######################################## 100.0%\n"
        "THOUGHT: downloaded with curl which streams to disk\n"
        "ANSWER: Downloaded the 2GB dataset file. The initial Python approach failed because `requests.get().content` loads the entire file into memory. I used `curl` instead, which streams directly to disk. For future large downloads in Python, use streaming: `requests.get(url, stream=True)` with chunked writing."),

    # 4438: TypeScript compilation error — strict null checks
    _tc(4438, "Build the TypeScript project",
        "THOUGHT: G:build TypeScript | H:tsconfig.json | N:tsc compile | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"npx tsc --build\"}\n"
        "OBSERVATION: src/api.ts(42,15): error TS2532: Object is possibly 'undefined'.\nsrc/api.ts(67,22): error TS2532: Object is possibly 'undefined'.\nsrc/utils.ts(15,8): error TS18048: 'config.port' is possibly 'undefined'.\n3 errors found.\n"
        "THOUGHT: XX:shell(strict null checks catching undefined access) | INFO: explain fix patterns\n"
        "ANSWER: TypeScript build failed with 3 strict null check errors. These need to be fixed in your source code:\n\n**Pattern 1 — Optional chaining:**\n```typescript\n// Before: obj.property.method()\n// After:  obj?.property?.method()\n```\n\n**Pattern 2 — Nullish coalescing:**\n```typescript\n// Before: const port = config.port\n// After:  const port = config.port ?? 3000\n```\n\n**Pattern 3 — Type narrowing:**\n```typescript\nif (obj !== undefined) {\n  obj.method()  // TypeScript knows it's defined here\n}\n```\n\nFix the 3 locations in `src/api.ts` (lines 42, 67) and `src/utils.ts` (line 15), then rebuild."),

    # 4439: Docker container exit code 137 (OOMKilled)
    _tc(4439, "Why does my Docker container keep crashing?",
        "THOUGHT: G:diagnose Docker crash | H:Docker container | N:check logs and status | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker ps -a --filter 'status=exited' --format '{{.Names}} {{.Status}}'\"}\n"
        "OBSERVATION: ml-worker Exited (137) 2 minutes ago\nml-worker Exited (137) 15 minutes ago\nml-worker Exited (137) 28 minutes ago\n"
        "THOUGHT: exit code 137 = SIGKILL, likely OOMKilled | check docker inspect\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker inspect ml-worker --format '{{.State.OOMKilled}} {{.HostConfig.Memory}}'\"}\n"
        "OBSERVATION: true 2147483648\n"
        "THOUGHT: confirmed OOMKilled with 2GB memory limit\n"
        "ANSWER: Your `ml-worker` container is being **OOM-killed** (Out of Memory). It has a 2GB memory limit but is exceeding it, causing the kernel to send SIGKILL (exit code 137).\n\nFixes:\n1. **Increase memory limit**: `docker run --memory=8g ml-worker`\n2. **Optimize memory usage** in your application (batch processing, generators instead of loading all data)\n3. **Add swap**: `docker run --memory=4g --memory-swap=8g ml-worker`\n4. **Check for memory leaks** with `docker stats ml-worker` while running"),
]
