"""Round 5 — Error Recovery SFT Examples (Batch 25).

Nums 4480-4499 (20 examples).
Focus: deployment errors, database migrations, CI/CD failures, configuration mistakes.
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

    # 4480: database migration fails — table already exists
    _tc(4480, "Run the database migrations",
        "THOUGHT: G:run database migrations | H:Flask/Alembic | N:migrate | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"flask db upgrade\"}\n"
        "OBSERVATION: sqlalchemy.exc.OperationalError: (sqlite3.OperationalError) table users already exists\n"
        "THOUGHT: XX:shell(migration trying to create table that already exists — migration state out of sync) | FIX: stamp current state\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"flask db stamp head && flask db migrate -m 'sync state' && flask db upgrade\"}\n"
        "OBSERVATION: INFO  [alembic.runtime.migration] Context impl SQLiteImpl.\nINFO  [alembic.runtime.migration] Running stamp_revision  -> abc123def456\nINFO  [alembic.runtime.migration] Running upgrade abc123def456 -> def456abc789\n"
        "THOUGHT: stamped current state and applied pending migrations\n"
        "ANSWER: Migrations applied. The migration state was out of sync with the actual database (tables existed but Alembic didn't know). I used `flask db stamp head` to mark the current state, then ran any pending migrations."),

    # 4481: nginx config test fails
    _tc(4481, "Reload the nginx configuration",
        "THOUGHT: G:reload nginx config | H:nginx | N:reload | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"nginx -t && nginx -s reload\"}\n"
        "OBSERVATION: nginx: [emerg] unknown directive \"proxy_passs\" in /etc/nginx/sites-enabled/app.conf:15\nnginx: configuration file /etc/nginx/nginx.conf test failed\n"
        "THOUGHT: XX:shell(typo in directive: proxy_passs instead of proxy_pass) | INFO: fix typo\n"
        "ANSWER: Nginx config test failed — there's a **typo on line 15** of `/etc/nginx/sites-enabled/app.conf`:\n\n```\nproxy_passs  →  proxy_pass\n```\n\nFix the typo, then run `nginx -t && nginx -s reload` to test and reload."),

    # 4482: Docker compose service dependency not ready
    _tc(4482, "Start the application stack",
        "THOUGHT: G:start application stack | H:docker-compose.yml | N:compose up | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker compose up -d\"}\n"
        "OBSERVATION: [+] Running 3/3\n ✔ Container postgres  Started\n ✔ Container redis     Started\n ✔ Container app       Started\n"
        "THOUGHT: all containers started — but check if app is actually healthy\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker compose logs app --tail 10\"}\n"
        "OBSERVATION: app    | ConnectionRefusedError: could not connect to postgres:5432\napp    | Retrying in 5 seconds...\napp    | ConnectionRefusedError: could not connect to postgres:5432\napp    | Max retries exceeded. Exiting.\n"
        "THOUGHT: XX:app crashed because postgres wasn't ready when app started | FIX: add health check or wait script\n"
        "ANSWER: The app container exited because PostgreSQL wasn't ready to accept connections yet, even though the container was \"started.\" Docker `depends_on` only waits for the container to start, not for the service inside to be ready.\n\n**Fix** — add a health check in `docker-compose.yml`:\n```yaml\nservices:\n  postgres:\n    image: postgres:15\n    healthcheck:\n      test: [\"CMD-SHELL\", \"pg_isready -U postgres\"]\n      interval: 5s\n      timeout: 5s\n      retries: 5\n  app:\n    depends_on:\n      postgres:\n        condition: service_healthy\n```\n\nThen restart: `docker compose up -d`"),

    # 4483: Python package version conflict with system package
    _tc(4483, "Install the latest version of scipy",
        "THOUGHT: G:install scipy | H:pip | N:install | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip install scipy\"}\n"
        "OBSERVATION: ERROR: Cannot install scipy==1.12.0 because these package versions have conflicting dependencies.\n\nThe conflict is caused by:\n    scipy 1.12.0 depends on numpy>=1.22.4\n    pandas 1.5.3 depends on numpy>=1.20.3; python_version < \"3.10\"\n\nResolutionImpossible: numpy version conflict\n"
        "THOUGHT: XX:shell(scipy needs newer numpy but pandas pins an older version) | FIX: upgrade pandas first\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip install --upgrade pandas numpy scipy\"}\n"
        "OBSERVATION: Successfully installed numpy-1.26.4 pandas-2.2.1 scipy-1.12.0\n"
        "THOUGHT: upgrading all three together resolved the conflict\n"
        "ANSWER: Installed scipy 1.12.0. The initial conflict was because your old pandas version constrained numpy to a version incompatible with the latest scipy. Upgrading pandas, numpy, and scipy together resolved all version constraints."),

    # 4484: SSH key rejected — wrong permissions
    _tc(4484, "SSH into the production server",
        "THOUGHT: G:SSH to production | H:SSH key | N:connect | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"ssh deploy@prod.example.com\"}\n"
        "OBSERVATION: @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@\n@         WARNING: UNPROTECTED PRIVATE KEY FILE!          @\n@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@\nPermissions 0644 for '/home/user/.ssh/id_rsa' are too open.\n"
        "THOUGHT: XX:shell(SSH key file permissions too permissive — needs 600) | FIX: fix permissions\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"chmod 600 ~/.ssh/id_rsa && ssh deploy@prod.example.com\"}\n"
        "OBSERVATION: Welcome to Ubuntu 22.04 LTS\ndeploy@prod:~$\n"
        "THOUGHT: connected after fixing key permissions\n"
        "ANSWER: Connected to production server. SSH rejected the key because its permissions were too open (644 = world-readable). I set them to 600 (owner read/write only), which is required for SSH private keys."),

    # 4485: Alembic autogenerate detects no changes
    _tc(4485, "Generate a migration for my new model",
        "THOUGHT: G:generate Alembic migration | H:Flask + SQLAlchemy | N:auto-generate migration | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"flask db migrate -m 'add products table'\"}\n"
        "OBSERVATION: INFO  [alembic.env] No changes in schema detected.\n"
        "THOUGHT: XX:shell(no changes detected — model likely not imported in env.py) | FIX: check imports\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"grep -n 'import' migrations/env.py | head -10\"}\n"
        "OBSERVATION: 1:from alembic import context\n2:from flask import current_app\n5:target_metadata = current_app.extensions['migrate'].db.metadata\n"
        "THOUGHT: env.py doesn't explicitly import models — need to ensure models are imported before metadata is accessed\n"
        "ANSWER: Alembic can't detect your new model because it's not being imported. The model needs to be loaded before Alembic reads the metadata.\n\n**Fix** — ensure your model is imported in your Flask app factory or in `migrations/env.py`:\n\n```python\n# In your app's __init__.py or where you create the app:\nfrom models import User, Product  # Import all models\n```\n\nOr add to `migrations/env.py`:\n```python\nfrom app.models import *  # Import all models for Alembic\n```\n\nThen run `flask db migrate -m 'add products table'` again."),

    # 4486: GitHub Actions workflow fails — secret not set
    _tc(4486, "Why did my GitHub Actions deployment fail?",
        "THOUGHT: G:diagnose GitHub Actions failure | H:CI/CD | N:check workflow logs | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"gh run list --limit 5 --json status,name,conclusion | python -c \\\"import json,sys; [print(f'{r[\\\\\\\"name\\\\\\\"]:30} {r[\\\\\\\"conclusion\\\\\\\"]}') for r in json.load(sys.stdin)]\\\"\"}\n"
        "OBSERVATION: Deploy to Production            failure\nRun Tests                      success\nLint                           success\n"
        "THOUGHT: deploy failed but tests passed — check deploy logs\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"gh run view --log-failed 2>&1 | tail -20\"}\n"
        "OBSERVATION: Error: Input required and not supplied: aws-access-key-id\n  The secret `AWS_ACCESS_KEY_ID` was not found in this repository's secrets.\n"
        "THOUGHT: missing GitHub secret — AWS credentials not configured\n"
        "ANSWER: Deployment failed because the **`AWS_ACCESS_KEY_ID` secret** is not configured in your GitHub repository.\n\n**Fix:**\n1. Go to your repo → Settings → Secrets and variables → Actions\n2. Click \"New repository secret\"\n3. Add `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`\n\nOr via CLI:\n```bash\ngh secret set AWS_ACCESS_KEY_ID\ngh secret set AWS_SECRET_ACCESS_KEY\n```"),

    # 4487: Python pydantic validation error
    _tc(4487, "Run my API server",
        "THOUGHT: G:run API server | H:FastAPI | N:start server | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"uvicorn main:app --reload\"}\n"
        "OBSERVATION: pydantic.errors.PydanticUserError: Field 'model_name' has conflict with protected namespace 'model_'\n\nIf you want to use this field name, you can disable the namespace protection:\n  model_config = ConfigDict(protected_namespaces=())\n"
        "THOUGHT: XX:shell(Pydantic v2 reserves model_ prefix for internal use) | INFO: explain fix\n"
        "ANSWER: Your FastAPI server failed because Pydantic v2 reserves the `model_` prefix for internal methods. Any field starting with `model_` triggers this error.\n\n**Fix options:**\n\n1. **Rename the field** (recommended):\n```python\nclass MySchema(BaseModel):\n    name: str  # instead of model_name\n```\n\n2. **Disable namespace protection**:\n```python\nfrom pydantic import BaseModel, ConfigDict\n\nclass MySchema(BaseModel):\n    model_config = ConfigDict(protected_namespaces=())\n    model_name: str  # now allowed\n```"),

    # 4488: npm ci fails in CI — lock file out of date
    _tc(4488, "My CI pipeline keeps failing on npm install",
        "THOUGHT: G:diagnose CI npm install failure | H:CI pipeline | N:check error | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"npm ci\"}\n"
        "OBSERVATION: npm ERR! `npm ci` can only install packages when your package.json and package-lock.json or npm-shrinkwrap.json are in sync. Please update your lock file with `npm install`.\n"
        "THOUGHT: XX:shell(package-lock.json out of sync with package.json) | FIX: update lock file locally and commit\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"npm install && echo 'Lock file updated'\"}\n"
        "OBSERVATION: added 1 package, removed 2 packages, changed 5 packages\nLock file updated\n"
        "THOUGHT: lock file regenerated — needs to be committed\n"
        "ANSWER: The CI failure is because `package-lock.json` is out of sync with `package.json`. Someone edited `package.json` (added/changed dependencies) without running `npm install` to update the lock file.\n\n**Fix:**\n1. Run `npm install` locally (already done)\n2. Commit the updated `package-lock.json`:\n```bash\ngit add package-lock.json\ngit commit -m 'Update package-lock.json'\ngit push\n```\n\n**Prevention:** Always run `npm install` after manually editing `package.json`, and always commit `package-lock.json`."),

    # 4489: AWS CLI credentials expired
    _tc(4489, "List my S3 buckets",
        "THOUGHT: G:list S3 buckets | H:AWS CLI | N:s3 ls | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"aws s3 ls\"}\n"
        "OBSERVATION: An error occurred (ExpiredToken) when calling the ListBuckets operation: The security token included in the request is expired\n"
        "THOUGHT: XX:shell(AWS session token expired) | INFO: need to refresh credentials\n"
        "ANSWER: Your AWS session token has expired. Depending on how you authenticate:\n\n**SSO (recommended):**\n```bash\naws sso login --profile your-profile\n```\n\n**MFA temporary credentials:**\n```bash\naws sts get-session-token --serial-number arn:aws:iam::123456:mfa/user --token-code 123456\n```\n\n**Long-lived keys** (if using `~/.aws/credentials`):\n- Keys don't expire, but session tokens do\n- Remove `aws_session_token` from credentials file if present\n\n**Using aws-vault** (best practice):\n```bash\naws-vault exec my-profile -- aws s3 ls\n```"),

    # 4490: Webpack dev server hot reload not working
    _tc(4490, "Why isn't hot reload working in my webpack dev server?",
        "THOUGHT: G:webpack hot reload broken | H:webpack project | N:diagnose | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"cat webpack.config.js | grep -A5 'devServer'\"}\n"
        "OBSERVATION: devServer: {\n    static: './dist',\n    port: 3000,\n    hot: false,\n  },\n"
        "THOUGHT: hot reload is explicitly set to false\n"
        "ANSWER: Hot reload is **disabled** in your webpack config — `hot: false` on line 4 of the `devServer` block.\n\n**Fix** — change to:\n```javascript\ndevServer: {\n    static: './dist',\n    port: 3000,\n    hot: true,  // Enable hot module replacement\n},\n```\n\nAlso ensure you have the HMR plugin or that `hot: true` automatically adds it (webpack 5+ does this automatically)."),

    # 4491: PostgreSQL migration fails — column type change
    _tc(4491, "Run the database migration to change the price column type",
        "THOUGHT: G:run migration for column type change | H:PostgreSQL + Alembic | N:migrate | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"flask db upgrade\"}\n"
        "OBSERVATION: sqlalchemy.exc.ProgrammingError: (psycopg2.errors.CannotCoerce) column \"price\" cannot be cast automatically to type numeric\nHINT: You might need to specify \"USING price::numeric\".\n"
        "THOUGHT: XX:shell(PostgreSQL can't auto-cast column type — needs explicit USING clause) | FIX: modify migration\n"
        "ANSWER: PostgreSQL can't automatically convert the `price` column to `numeric` type. You need to modify your migration file to include an explicit cast.\n\n**Fix** — edit the migration's `upgrade()` function:\n```python\ndef upgrade():\n    op.execute('ALTER TABLE products ALTER COLUMN price TYPE NUMERIC USING price::numeric')\n```\n\nInstead of:\n```python\n    op.alter_column('products', 'price', type_=sa.Numeric())  # This fails\n```\n\nThen run `flask db upgrade` again."),

    # 4492: Python script runs but produces wrong output — encoding
    _tc(4492, "My script writes to a file but the output has weird characters",
        "THOUGHT: G:file output encoding issue | H:Python file writing | N:diagnose encoding | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -c \\\"with open('output.txt') as f: print(repr(f.read()[:100]))\\\"\"}\n"
        "OBSERVATION: 'ï»¿Name,Email,City\\r\\nJohn,john@example.com,New York\\r\\n'\n"
        "THOUGHT: ï»¿ is the UTF-8 BOM (Byte Order Mark) — file was written with BOM encoding\n"
        "ANSWER: Your output file has a **UTF-8 BOM** (Byte Order Mark) — the `ï»¿` characters at the start. This happens when writing with `encoding='utf-8-sig'` or when the file was created by Excel.\n\n**Fix** — use plain UTF-8 when writing:\n```python\nwith open('output.txt', 'w', encoding='utf-8') as f:  # NOT 'utf-8-sig'\n    f.write(data)\n```\n\n**To read files with BOM:**\n```python\nwith open('input.txt', encoding='utf-8-sig') as f:  # Strips BOM automatically\n    data = f.read()\n```"),

    # 4493: Docker network connectivity between containers
    _tc(4493, "My app container can't connect to the database container",
        "THOUGHT: G:Docker inter-container connectivity | H:Docker | N:diagnose networking | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker network ls --format '{{.Name}}' && echo '---' && docker inspect app --format '{{range .NetworkSettings.Networks}}{{.NetworkID}}{{end}}' && echo '---' && docker inspect postgres --format '{{range .NetworkSettings.Networks}}{{.NetworkID}}{{end}}'\"}\n"
        "OBSERVATION: bridge\nhost\nnone\nmyapp_default\n---\n7a8b9c0d1e2f\n---\n3f4e5d6c7b8a\n"
        "THOUGHT: different network IDs — containers are on different networks | that's why they can't communicate\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker network connect myapp_default postgres\"}\n"
        "OBSERVATION: \n"
        "THOUGHT: connected postgres to the same network as app\n"
        "ANSWER: Your app and database containers were on **different Docker networks** — that's why they couldn't communicate. I connected the postgres container to the `myapp_default` network.\n\nNow your app can reach postgres using the container name as hostname: `postgres://postgres:5432`.\n\n**Prevention:** Use `docker-compose.yml` to define both services — Compose automatically puts them on the same network."),

    # 4494: Python import order causing issues
    _tc(4494, "My Flask app crashes on import",
        "THOUGHT: G:Flask import crash | H:Flask app | N:diagnose | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -c \\\"from app import create_app\\\" 2>&1\"}\n"
        "OBSERVATION: ImportError: cannot import name 'login_required' from 'flask' (/venv/lib/python3.12/site-packages/flask/__init__.py)\n"
        "THOUGHT: XX:shell(login_required is from flask_login, not flask) | FIX: wrong import source\n"
        "ANSWER: Import error — `login_required` is from **`flask_login`**, not `flask`.\n\n**Fix:**\n```python\n# Wrong:\nfrom flask import login_required\n\n# Correct:\nfrom flask_login import login_required\n```\n\nAlso make sure `flask-login` is installed: `pip install flask-login`"),

    # 4495: Celery task silently fails
    _mt(4495, "My Celery background tasks aren't running",
        "<|im_start|>assistant\n"
        "THOUGHT: G:diagnose Celery task failure | H:Celery + Redis | N:check worker status | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"celery -A myapp inspect active 2>&1 | head -10\"}\n"
        "OBSERVATION: Error: No nodes replied within time constraint.\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: no workers running — check if Celery process is up\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Process | Where-Object {$_.Name -match 'celery'} | Select-Object Name, Id\"}\n"
        "OBSERVATION: \n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: no Celery workers running at all — they need to be started separately from the web app\n"
        "ANSWER: Your Celery tasks aren't running because **no Celery workers are started**. The Celery worker is a separate process from your web application.\n\n**Start a worker:**\n```bash\ncelery -A myapp worker --loglevel=info\n```\n\n**For development** (with auto-reload):\n```bash\ncelery -A myapp worker --loglevel=debug --autoreload\n```\n\n**For production** (use a process manager like systemd or supervisor):\n```ini\n[program:celery]\ncommand=celery -A myapp worker --loglevel=info --concurrency=4\nautorestart=true\n```\n\nCommon misconception: Celery tasks are *defined* in your app code but *executed* by worker processes.\n"
        "<|im_end|>"),

    # 4496: Python type hint causes runtime error
    _tc(4496, "My Python script crashes with a NameError about a type hint",
        "THOUGHT: G:type hint NameError | H:Python | N:diagnose | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python main.py 2>&1 | tail -5\"}\n"
        "OBSERVATION: NameError: name 'list' is not defined\n  File \"main.py\", line 5\n    def process(items: list[str]) -> dict[str, int]:\n"
        "THOUGHT: XX:shell(list[str] syntax requires Python 3.9+ — user is on older version) | FIX: use typing module\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python --version\"}\n"
        "OBSERVATION: Python 3.8.10\n"
        "THOUGHT: confirmed Python 3.8 — lowercase generics (list[str]) not supported until 3.9\n"
        "ANSWER: Your Python version (3.8) doesn't support lowercase generic types like `list[str]` — that syntax was added in Python 3.9.\n\n**Fix options:**\n\n1. **Use `typing` module** (compatible with 3.8):\n```python\nfrom typing import List, Dict\ndef process(items: List[str]) -> Dict[str, int]:\n```\n\n2. **Use `from __future__` import** (3.7+):\n```python\nfrom __future__ import annotations  # Add at top of file\ndef process(items: list[str]) -> dict[str, int]:  # Now works\n```\n\n3. **Upgrade Python** to 3.9+ (recommended)"),

    # 4497: MySQL connection fails — too many connections
    _tc(4497, "Connect to the MySQL database",
        "THOUGHT: G:connect to MySQL | H:database | N:connection | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import mysql.connector\\nconn = mysql.connector.connect(host='localhost', user='root', password='root', database='myapp')\\ncur = conn.cursor()\\ncur.execute('SELECT COUNT(*) FROM users')\\nresult = cur.fetchone()[0]\\nconn.close()\\nresult\"}\n"
        "OBSERVATION: mysql.connector.errors.OperationalError: 1040 (HY000): Too many connections\n"
        "THOUGHT: XX:code_execute(connection limit reached — too many open connections) | FIX: check and cleanup\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"mysql -u root -proot -e \\\"SHOW STATUS LIKE 'Threads_connected'; SHOW VARIABLES LIKE 'max_connections';\\\"\"}\n"
        "OBSERVATION: Threads_connected    151\nmax_connections      151\n"
        "THOUGHT: exactly at max (151) — connections not being closed properly\n"
        "ANSWER: MySQL has reached its **maximum connection limit** (151 connections in use out of 151 allowed). Your application likely has a connection leak — connections being opened but never closed.\n\n**Immediate fix:**\n```sql\n-- Kill idle connections:\nSELECT CONCAT('KILL ', id, ';') FROM information_schema.processlist WHERE Command = 'Sleep' AND Time > 300;\n```\n\n**Permanent fixes:**\n1. **Use connection pooling**: SQLAlchemy's pool, or `mysql.connector.pooling`\n2. **Always close connections**: Use context managers (`with` blocks)\n3. **Increase limit**: `SET GLOBAL max_connections = 300;` (temporary) or edit `my.cnf`\n4. **Set wait timeout**: `SET GLOBAL wait_timeout = 300;` (kill idle connections after 5 min)"),

    # 4498: ESLint config conflict between plugins
    _tc(4498, "Run the linter on my TypeScript project",
        "THOUGHT: G:run ESLint | H:TypeScript project | N:lint | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"npx eslint src/ --ext .ts,.tsx\"}\n"
        "OBSERVATION: ESLint couldn't determine the plugin \"@typescript-eslint\" uniquely.\n\n- /project/node_modules/@typescript-eslint/eslint-plugin (loaded in \".eslintrc.json\")\n- /project/node_modules/eslint-config-airbnb-typescript/node_modules/@typescript-eslint/eslint-plugin\n\nPlease remove the \"plugins\" from \".eslintrc.json\"\n"
        "THOUGHT: XX:shell(duplicate @typescript-eslint plugin — installed at two levels) | FIX: deduplicate\n"
        "ANSWER: ESLint found **duplicate** `@typescript-eslint` plugin installations — one at the project level and one nested inside `eslint-config-airbnb-typescript`.\n\n**Fix:**\n1. Remove the duplicate: `npm dedupe`\n2. If that doesn't work, ensure consistent versions:\n```bash\nnpm ls @typescript-eslint/eslint-plugin\n# Check which versions are installed\nnpm install @typescript-eslint/eslint-plugin@latest\n```\n3. Or remove the explicit plugin from `.eslintrc.json` (the config already includes it):\n```json\n{\n  \"extends\": [\"airbnb-typescript\"],\n  // Remove: \"plugins\": [\"@typescript-eslint\"]\n}\n```"),

    # 4499: Python subprocess hangs — deadlock on pipe
    _tc(4499, "My Python script hangs when running a subprocess",
        "THOUGHT: G:subprocess hang | H:Python | N:diagnose deadlock | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -c \\\"import subprocess; p = subprocess.Popen(['python', '-c', 'import sys; sys.stdout.write(\\\\\\\"x\\\\\\\" * 1000000)'], stdout=subprocess.PIPE, stderr=subprocess.PIPE); stdout = p.stdout.read(); print(len(stdout))\\\"\"}\n"
        "OBSERVATION: (hangs for 30 seconds then timeout)\n"
        "THOUGHT: XX:shell(pipe buffer deadlock — stdout pipe fills up, process blocks, parent blocks reading) | FIX: use communicate()\n"
        "ANSWER: Your subprocess is **deadlocking** because the pipe buffer fills up. Here's what happens:\n\n1. Child writes large output to stdout\n2. Pipe buffer fills up (~65KB on most systems)\n3. Child blocks waiting for buffer to drain\n4. Parent blocks waiting for child to finish before reading\n5. **Deadlock** — both sides waiting for each other\n\n**Fix — use `communicate()` instead of reading pipes directly:**\n```python\nimport subprocess\np = subprocess.Popen(['python', 'script.py'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)\nstdout, stderr = p.communicate()  # Reads both pipes simultaneously\n```\n\nOr for simpler cases:\n```python\nresult = subprocess.run(['python', 'script.py'], capture_output=True, text=True)\nprint(result.stdout)\n```\n\n`subprocess.run()` and `.communicate()` handle pipe buffering correctly by reading stdout and stderr concurrently."),
]
