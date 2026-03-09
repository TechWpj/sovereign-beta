"""Round 5 — Error Recovery SFT Examples (Batch 25).

Nums 4480-4499 (20 examples).
Focus: deployment errors, database migrations, CI/CD failures, configuration mistakes.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, mt as _mt


EXAMPLES: List[Dict] = [

    # 4480: database migration fails — table already exists
    _mt(4480, "Run the database migrations",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- migrations can fail if DB state is out of sync.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run flask db upgrade directly. (Risk: MEDIUM, Time: fast)\n"
        "Option B: Check current migration state first. (Risk: LOW, Time: slower)\n"
        "Selection: Option A --- standard migration command.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Migrations applied, or state mismatch error if DB already has tables.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "flask db upgrade"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: sqlalchemy.exc.OperationalError: (sqlite3.OperationalError) table users already exists<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Migration state out of sync --- table exists but Alembic does not know.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Stamp head to sync state then migrate. (Risk: LOW)\n"
        "Option B: Drop tables and re-migrate. (Risk: HIGH --- data loss)\n"
        "Selection: Option A --- stamp current state and apply pending changes.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Stamping head then migrating resolves the sync issue.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "flask db stamp head && flask db migrate -m \'sync state\' && flask db upgrade"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: INFO  [alembic.runtime.migration] Context impl SQLiteImpl.\nINFO  [alembic.runtime.migration] Running stamp_revision  -> abc123def456\nINFO  [alembic.runtime.migration] Running upgrade abc123def456 -> def456abc789<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- stamped and applied pending migrations.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: accurately report root cause.\n\n"
        "ANSWER: Migrations applied. The migration state was out of sync with the actual database (tables existed but Alembic didn't know). I used `flask db stamp head` to mark the current state, then ran any pending migrations.<|im_end|>"),

    # 4481: nginx config test fails
    _mt(4481, "Reload the nginx configuration",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- nginx config can have syntax errors.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Test and reload nginx in one step. (Risk: LOW, Time: fast)\n"
        "Option B: Test config first, reload only if test passes. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- nginx -t already validates before reloading.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Config test passes and nginx reloads, or syntax error reported.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "nginx -t && nginx -s reload"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: nginx: [emerg] unknown directive \"proxy_passs\" in /etc/nginx/sites-enabled/app.conf:15\nnginx: configuration file /etc/nginx/nginx.conf test failed<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Typo in nginx config --- proxy_passs instead of proxy_pass.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: report exact error location and fix.\n\n"
        "ANSWER: Nginx config test failed --- there's a **typo on line 15** of `/etc/nginx/sites-enabled/app.conf`:\n\n```\nproxy_passs  ->  proxy_pass\n```\n\nFix the typo, then run `nginx -t && nginx -s reload` to test and reload.<|im_end|>"),

    # 4482: Docker compose service dependency not ready
    _mt(4482, "Start the application stack",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- compose up may succeed but services can fail internally.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: docker compose up -d. (Risk: MEDIUM, Time: fast)\n"
        "Option B: docker compose up -d then verify health. (Risk: LOW, Time: moderate)\n"
        "Selection: Option A --- start the stack.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Containers start, but app may fail if postgres is not ready.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker compose up -d"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [+] Running 3/3\n ✔ Container postgres  Started\n ✔ Container redis     Started\n ✔ Container app       Started<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: LOW. Containers started but app health unknown --- verify logs.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check app container logs. (Risk: LOW)\n"
        "Option B: Assume app is healthy. (Risk: HIGH)\n"
        "Selection: Option A --- verify app is actually working.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: App may have connection errors if postgres was not ready.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker compose logs app --tail 10"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: app    | ConnectionRefusedError: could not connect to postgres:5432\napp    | Retrying in 5 seconds...\napp    | ConnectionRefusedError: could not connect to postgres:5432\napp    | Max retries exceeded. Exiting.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Prediction confirmed --- app crashed because postgres was not ready to accept connections.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: explain the root cause and provide a lasting fix.\n\n"
        "ANSWER: The app container exited because PostgreSQL wasn't ready to accept connections yet, even though the container was \"started.\" Docker `depends_on` only waits for the container to start, not for the service inside to be ready.\n\n**Fix** --- add a health check in `docker-compose.yml`:\n```yaml\nservices:\n  postgres:\n    image: postgres:15\n    healthcheck:\n      test: [\"CMD-SHELL\", \"pg_isready -U postgres\"]\n      interval: 5s\n      timeout: 5s\n      retries: 5\n  app:\n    depends_on:\n      postgres:\n        condition: service_healthy\n```\n\nThen restart: `docker compose up -d`<|im_end|>"),

    # 4483: Python package version conflict with system package
    _mt(4483, "Install the latest version of scipy",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- pip install may hit dependency conflicts.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: pip install scipy. (Risk: MEDIUM, Time: fast)\n"
        "Option B: pip install --upgrade scipy numpy pandas together. (Risk: LOW, Time: moderate)\n"
        "Selection: Option A --- try simple install first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Install succeeds or numpy version conflict arises.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install scipy"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Cannot install scipy==1.12.0 because these package versions have conflicting dependencies.\n\nThe conflict is caused by:\n    scipy 1.12.0 depends on numpy>=1.22.4\n    pandas 1.5.3 depends on numpy>=1.20.3; python_version < \"3.10\"\n\nResolutionImpossible: numpy version conflict<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Dependency conflict --- scipy needs newer numpy but old pandas constrains it.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Upgrade pandas, numpy, and scipy together. (Risk: LOW)\n"
        "Option B: Force install scipy, break pandas. (Risk: HIGH)\n"
        "Selection: Option A --- upgrade all three to compatible versions.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Upgrading all three resolves the conflict.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install --upgrade pandas numpy scipy"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Successfully installed numpy-1.26.4 pandas-2.2.1 scipy-1.12.0<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- all three upgraded together.\n\n"
        "ANSWER: Installed scipy 1.12.0. The initial conflict was because your old pandas version constrained numpy to a version incompatible with the latest scipy. Upgrading pandas, numpy, and scipy together resolved all version constraints.<|im_end|>"),

    # 4484: SSH key rejected — wrong permissions
    _mt(4484, "SSH into the production server",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- SSH connections depend on key permissions and network access.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: SSH directly. (Risk: MEDIUM, Time: fast)\n"
        "Option B: Verify key permissions first. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- attempt connection.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Connection succeeds, or key permission/auth error.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "ssh deploy@prod.example.com"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@\n@         WARNING: UNPROTECTED PRIVATE KEY FILE!          @\n@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@\nPermissions 0644 for '/home/user/.ssh/id_rsa' are too open.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. SSH key permissions too permissive --- 644 is world-readable, needs 600.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fix permissions and retry SSH. (Risk: LOW)\n"
        "Option B: Use password auth instead. (Risk: MEDIUM)\n"
        "Selection: Option A --- fix key permissions.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Connection succeeds after chmod 600.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "chmod 600 ~/.ssh/id_rsa && ssh deploy@prod.example.com"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Welcome to Ubuntu 22.04 LTS\ndeploy@prod:~$<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- connected after fixing key permissions.\n\n"
        "ANSWER: Connected to production server. SSH rejected the key because its permissions were too open (644 = world-readable). I set them to 600 (owner read/write only), which is required for SSH private keys.<|im_end|>"),

    # 4485: Alembic autogenerate detects no changes
    _mt(4485, "Generate a migration for my new model",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- auto-generate depends on model imports being visible to Alembic.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run flask db migrate directly. (Risk: MEDIUM, Time: fast)\n"
        "Option B: Verify models are imported first. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- attempt migration generation.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Migration generated, or no changes detected if model not imported.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "flask db migrate -m \'add products table\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: INFO  [alembic.env] No changes in schema detected.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No changes detected --- model likely not imported in env.py.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check env.py imports. (Risk: LOW)\n"
        "Option B: Manually write migration. (Risk: MEDIUM)\n"
        "Selection: Option A --- verify the model is imported before metadata read.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: env.py does not import the models module.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "grep -n \'import\' migrations/env.py | head -10"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1:from alembic import context\n2:from flask import current_app\n5:target_metadata = current_app.extensions['migrate'].db.metadata<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- env.py does not import any models.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: explain the root cause clearly.\n\n"
        "ANSWER: Alembic can't detect your new model because it's not being imported. The model needs to be loaded before Alembic reads the metadata.\n\n**Fix** --- ensure your model is imported in your Flask app factory or in `migrations/env.py`:\n\n```python\n# In your app's __init__.py or where you create the app:\nfrom models import User, Product  # Import all models\n```\n\nOr add to `migrations/env.py`:\n```python\nfrom app.models import *  # Import all models for Alembic\n```\n\nThen run `flask db migrate -m 'add products table'` again.<|im_end|>"),

    # 4486: GitHub Actions workflow fails — secret not set
    _mt(4486, "Why did my GitHub Actions deployment fail?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- CI/CD failures have many possible causes.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List recent workflow runs. (Risk: LOW, Time: fast)\n"
        "Option B: Check workflow YAML directly. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- check recent run status and identify which step failed.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Deploy workflow failed, test and lint passed.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "gh run list --limit 5 --json status,name,conclusion | python -c \\"import json,sys; [print(f\'{r[\\\\\\\\\\"name\\\\\\\\\\"]:30} {r[\\\\\\\\\\"conclusion\\\\\\\\\\"]}\') for r in json.load(sys.stdin)]\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Deploy to Production            failure\nRun Tests                      success\nLint                           success<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: LOW. Deploy failed, tests and lint passed --- need to check deploy logs.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: View the failed run logs. (Risk: LOW)\n"
        "Option B: Check workflow YAML for issues. (Risk: LOW)\n"
        "Selection: Option A --- get the actual error from logs.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Missing secret or deployment credential error.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "gh run view --log-failed 2>&1 | tail -20"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Input required and not supplied: aws-access-key-id\n  The secret `AWS_ACCESS_KEY_ID` was not found in this repository's secrets.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- missing AWS credentials secret.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: report exact missing secret.\n\n"
        "ANSWER: Deployment failed because the **`AWS_ACCESS_KEY_ID` secret** is not configured in your GitHub repository.\n\n**Fix:**\n1. Go to your repo -> Settings -> Secrets and variables -> Actions\n2. Click \"New repository secret\"\n3. Add `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`\n\nOr via CLI:\n```bash\ngh secret set AWS_ACCESS_KEY_ID\ngh secret set AWS_SECRET_ACCESS_KEY\n```<|im_end|>"),

    # 4487: Python pydantic validation error
    _mt(4487, "Run my API server",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- server startup may fail on config or import errors.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Start uvicorn directly. (Risk: MEDIUM, Time: fast)\n"
        "Option B: Check requirements first. (Risk: LOW, Time: slower)\n"
        "Selection: Option A --- attempt server startup.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Server starts, or import/config error surfaces.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "uvicorn main:app --reload"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: pydantic.errors.PydanticUserError: Field 'model_name' has conflict with protected namespace 'model_'\n\nIf you want to use this field name, you can disable the namespace protection:\n  model_config = ConfigDict(protected_namespaces=())<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Pydantic v2 reserves model_ prefix --- field model_name conflicts with internal namespace.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: explain both fix options.\n\n"
        "ANSWER: Your FastAPI server failed because Pydantic v2 reserves the `model_` prefix for internal methods. Any field starting with `model_` triggers this error.\n\n**Fix options:**\n\n1. **Rename the field** (recommended):\n```python\nclass MySchema(BaseModel):\n    name: str  # instead of model_name\n```\n\n2. **Disable namespace protection**:\n```python\nfrom pydantic import BaseModel, ConfigDict\n\nclass MySchema(BaseModel):\n    model_config = ConfigDict(protected_namespaces=())\n    model_name: str  # now allowed\n```<|im_end|>"),

    # 4488: npm ci fails in CI — lock file out of date
    _mt(4488, "My CI pipeline keeps failing on npm install",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- npm ci is strict about lock file sync.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run npm ci to reproduce the failure. (Risk: LOW, Time: fast)\n"
        "Option B: Diff package.json vs lock file. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- reproduce the exact CI error.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: npm ci fails because lock file is out of sync.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "npm ci"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: npm ERR! `npm ci` can only install packages when your package.json and package-lock.json or npm-shrinkwrap.json are in sync. Please update your lock file with `npm install`.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Lock file out of sync --- package.json was edited without running npm install.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run npm install to regenerate lock file. (Risk: LOW)\n"
        "Option B: Delete lock file and regenerate. (Risk: MEDIUM)\n"
        "Selection: Option A --- update the lock file.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: npm install updates the lock file, needs to be committed.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "npm install && echo \'Lock file updated\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: added 1 package, removed 2 packages, changed 5 packages\nLock file updated<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- lock file updated.\n\n"
        "ANSWER: The CI failure is because `package-lock.json` is out of sync with `package.json`. Someone edited `package.json` (added/changed dependencies) without running `npm install` to update the lock file.\n\n**Fix:**\n1. Run `npm install` locally (already done)\n2. Commit the updated `package-lock.json`:\n```bash\ngit add package-lock.json\ngit commit -m 'Update package-lock.json'\ngit push\n```\n\n**Prevention:** Always run `npm install` after manually editing `package.json`, and always commit `package-lock.json`.<|im_end|>"),

    # 4489: AWS CLI credentials expired
    _mt(4489, "List my S3 buckets",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- AWS CLI needs valid credentials.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run aws s3 ls. (Risk: MEDIUM, Time: fast)\n"
        "Option B: Verify credentials first. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- attempt the command.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Lists buckets, or credential/token expiry error.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "aws s3 ls"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: An error occurred (ExpiredToken) when calling the ListBuckets operation: The security token included in the request is expired<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. AWS session token expired.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: present multiple re-authentication options.\n\n"
        "ANSWER: Your AWS session token has expired. Depending on how you authenticate:\n\n**SSO (recommended):**\n```bash\naws sso login --profile your-profile\n```\n\n**MFA temporary credentials:**\n```bash\naws sts get-session-token --serial-number arn:aws:iam::123456:mfa/user --token-code 123456\n```\n\n**Long-lived keys** (if using `~/.aws/credentials`):\n- Keys don't expire, but session tokens do\n- Remove `aws_session_token` from credentials file if present\n\n**Using aws-vault** (best practice):\n```bash\naws-vault exec my-profile -- aws s3 ls\n```<|im_end|>"),

    # 4490: Webpack dev server hot reload not working
    _mt(4490, "Why isn't hot reload working in my webpack dev server?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- hot reload issues have multiple causes.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check webpack devServer config. (Risk: LOW, Time: fast)\n"
        "Option B: Check browser console for WS errors. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- start with config.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: hot: false in config, or HMR plugin missing.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cat webpack.config.js | grep -A5 \'devServer\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: devServer: {\n    static: './dist',\n    port: 3000,\n    hot: false,\n  },<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- hot reload explicitly set to false.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: straightforward config fix.\n\n"
        "ANSWER: Hot reload is **disabled** in your webpack config --- `hot: false` on line 4 of the `devServer` block.\n\n**Fix** --- change to:\n```javascript\ndevServer: {\n    static: './dist',\n    port: 3000,\n    hot: true,  // Enable hot module replacement\n},\n```\n\nAlso ensure you have the HMR plugin or that `hot: true` automatically adds it (webpack 5+ does this automatically).<|im_end|>"),

    # 4491: PostgreSQL migration fails — column type change
    _mt(4491, "Run the database migration to change the price column type",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- PostgreSQL column type changes require explicit casts.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run flask db upgrade directly. (Risk: MEDIUM, Time: fast)\n"
        "Option B: Review migration file first. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- attempt migration.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Migration fails with CannotCoerce error if USING clause is missing.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "flask db upgrade"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: sqlalchemy.exc.ProgrammingError: (psycopg2.errors.CannotCoerce) column \"price\" cannot be cast automatically to type numeric\nHINT: You might need to specify \"USING price::numeric\".<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. PostgreSQL cannot auto-cast column type --- needs explicit USING clause.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: provide exact migration fix.\n\n"
        "ANSWER: PostgreSQL can't automatically convert the `price` column to `numeric` type. You need to modify your migration file to include an explicit cast.\n\n**Fix** --- edit the migration's `upgrade()` function:\n```python\ndef upgrade():\n    op.execute('ALTER TABLE products ALTER COLUMN price TYPE NUMERIC USING price::numeric')\n```\n\nInstead of:\n```python\n    op.alter_column('products', 'price', type_=sa.Numeric())  # This fails\n```\n\nThen run `flask db upgrade` again.<|im_end|>"),

    # 4492: Python script runs but produces wrong output — encoding
    _mt(4492, "My script writes to a file but the output has weird characters",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- encoding issues depend on source and write method.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Inspect the output file raw bytes. (Risk: LOW, Time: fast)\n"
        "Option B: Check how the file is written. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- see what characters are actually in the file.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: BOM or encoding mismatch in the output.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"with open(\'output.txt\') as f: print(repr(f.read()[:100]))\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: '\\xef\\xbb\\xbfName,Email,City\\r\\nJohn,john@example.com,New York\\r\\n'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- UTF-8 BOM at start of file.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: explain both read and write fixes.\n\n"
        "ANSWER: Your output file has a **UTF-8 BOM** (Byte Order Mark) --- the `\\xef\\xbb\\xbf` characters at the start. This happens when writing with `encoding='utf-8-sig'` or when the file was created by Excel.\n\n**Fix** --- use plain UTF-8 when writing:\n```python\nwith open('output.txt', 'w', encoding='utf-8') as f:  # NOT 'utf-8-sig'\n    f.write(data)\n```\n\n**To read files with BOM:**\n```python\nwith open('input.txt', encoding='utf-8-sig') as f:  # Strips BOM automatically\n    data = f.read()\n```<|im_end|>"),

    # 4493: Docker network connectivity between containers
    _mt(4493, "My app container can't connect to the database container",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- Docker networking issues have several root causes.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check which networks the containers are on. (Risk: LOW, Time: fast)\n"
        "Option B: Try pinging from app to db. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- verify network topology.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Containers are on different Docker networks.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker network ls --format \'{{.Name}}\' && echo \'---\' && docker inspect app --format \'{{range .NetworkSettings.Networks}}{{.NetworkID}}{{end}}\' && echo \'---\' && docker inspect postgres --format \'{{range .NetworkSettings.Networks}}{{.NetworkID}}{{end}}\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: bridge\nhost\nnone\nmyapp_default\n---\n7a8b9c0d1e2f\n---\n3f4e5d6c7b8a<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Prediction confirmed --- different network IDs, containers cannot communicate.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Connect postgres to myapp_default network. (Risk: LOW)\n"
        "Option B: Recreate both on a shared network. (Risk: MEDIUM)\n"
        "Selection: Option A --- add postgres to the app network.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Connecting to same network enables inter-container DNS.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker network connect myapp_default postgres"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: <|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- postgres connected to myapp_default network.\n\n"
        "ANSWER: Your app and database containers were on **different Docker networks** --- that's why they couldn't communicate. I connected the postgres container to the `myapp_default` network.\n\nNow your app can reach postgres using the container name as hostname: `postgres://postgres:5432`.\n\n**Prevention:** Use `docker-compose.yml` to define both services --- Compose automatically puts them on the same network.<|im_end|>"),

    # 4494: Python import order causing issues
    _mt(4494, "My Flask app crashes on import",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- import errors can be wrong package, missing install, or wrong source.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Attempt to import and see the error. (Risk: LOW, Time: fast)\n"
        "Option B: Check installed packages. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- reproduce the error.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: ImportError from wrong module source.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"from app import create_app\\" 2>&1"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ImportError: cannot import name 'login_required' from 'flask' (/venv/lib/python3.12/site-packages/flask/__init__.py)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. login_required is from flask_login, not flask.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: report the exact wrong import.\n\n"
        "ANSWER: Import error --- `login_required` is from **`flask_login`**, not `flask`.\n\n**Fix:**\n```python\n# Wrong:\nfrom flask import login_required\n\n# Correct:\nfrom flask_login import login_required\n```\n\nAlso make sure `flask-login` is installed: `pip install flask-login`<|im_end|>"),

    # 4495: Celery task silently fails
    _mt(4495, "My Celery background tasks aren't running",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- Celery tasks require running workers.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check if Celery workers are active. (Risk: LOW, Time: fast)\n"
        "Option B: Check Redis/broker connectivity. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- verify workers are running.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: No active Celery workers found.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "celery -A myapp inspect active 2>&1 | head -10"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: No nodes replied within time constraint.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Prediction confirmed --- no Celery workers running.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check if a celery process exists. (Risk: LOW)\n"
        "Option B: Start a worker. (Risk: LOW)\n"
        "Selection: Option A --- confirm no processes before advising.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: No celery process found in task list.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Where-Object {$_.Name -match \'celery\'} | Select-Object Name, Id"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: <|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- no Celery workers running at all.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: explain that workers are a separate process.\n\n"
        "ANSWER: Your Celery tasks aren't running because **no Celery workers are started**. The Celery worker is a separate process from your web application.\n\n**Start a worker:**\n```bash\ncelery -A myapp worker --loglevel=info\n```\n\n**For development** (with auto-reload):\n```bash\ncelery -A myapp worker --loglevel=debug --autoreload\n```\n\n**For production** (use a process manager like systemd or supervisor):\n```ini\n[program:celery]\ncommand=celery -A myapp worker --loglevel=info --concurrency=4\nautorestart=true\n```\n\nCommon misconception: Celery tasks are *defined* in your app code but *executed* by worker processes.<|im_end|>"),

    # 4496: Python type hint causes runtime error
    _mt(4496, "My Python script crashes with a NameError about a type hint",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- type hint errors depend on Python version.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run the script and capture the error. (Risk: LOW, Time: fast)\n"
        "Option B: Check Python version first. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- reproduce the error.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Lowercase generic syntax (list[str]) on Python < 3.9.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python main.py 2>&1 | tail -5"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: NameError: name 'list' is not defined\n  File \"main.py\", line 5\n    def process(items: list[str]) -> dict[str, int]:<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Prediction confirmed --- list[str] syntax requires Python 3.9+.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Verify Python version. (Risk: LOW)\n"
        "Option B: Advise fix immediately. (Risk: MEDIUM)\n"
        "Selection: Option A --- confirm the version.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Python 3.8 or older.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python --version"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Python 3.8.10<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- Python 3.8, lowercase generics not supported.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: present all fix options.\n\n"
        "ANSWER: Your Python version (3.8) doesn't support lowercase generic types like `list[str]` --- that syntax was added in Python 3.9.\n\n**Fix options:**\n\n1. **Use `typing` module** (compatible with 3.8):\n```python\nfrom typing import List, Dict\ndef process(items: List[str]) -> Dict[str, int]:\n```\n\n2. **Use `from __future__` import** (3.7+):\n```python\nfrom __future__ import annotations  # Add at top of file\ndef process(items: list[str]) -> dict[str, int]:  # Now works\n```\n\n3. **Upgrade Python** to 3.9+ (recommended)<|im_end|>"),

    # 4497: MySQL connection fails — too many connections
    _mt(4497, "Connect to the MySQL database",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- database connections depend on server state.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Connect via code_execute. (Risk: MEDIUM, Time: fast)\n"
        "Option B: Check connection count first via shell. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- attempt the connection.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Connection succeeds, or too many connections error.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import mysql.connector\\nconn = mysql.connector.connect(host=\'localhost\', user=\'root\', password=\'root\', database=\'myapp\')\\ncur = conn.cursor()\\ncur.execute(\'SELECT COUNT(*) FROM users\')\\nresult = cur.fetchone()[0]\\nconn.close()\\nresult"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: mysql.connector.errors.OperationalError: 1040 (HY000): Too many connections<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Connection limit reached --- too many open connections.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check current connection count vs max. (Risk: LOW)\n"
        "Option B: Increase max_connections. (Risk: MEDIUM)\n"
        "Selection: Option A --- diagnose how many connections are in use.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Threads_connected near or at max_connections.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "mysql -u root -proot -e \\"SHOW STATUS LIKE \'Threads_connected\'; SHOW VARIABLES LIKE \'max_connections\';\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Threads_connected    151\nmax_connections      151<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- exactly at max (151/151).\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: explain the leak and provide both immediate and permanent fixes.\n\n"
        "ANSWER: MySQL has reached its **maximum connection limit** (151 connections in use out of 151 allowed). Your application likely has a connection leak --- connections being opened but never closed.\n\n**Immediate fix:**\n```sql\n-- Kill idle connections:\nSELECT CONCAT('KILL ', id, ';') FROM information_schema.processlist WHERE Command = 'Sleep' AND Time > 300;\n```\n\n**Permanent fixes:**\n1. **Use connection pooling**: SQLAlchemy's pool, or `mysql.connector.pooling`\n2. **Always close connections**: Use context managers (`with` blocks)\n3. **Increase limit**: `SET GLOBAL max_connections = 300;` (temporary) or edit `my.cnf`\n4. **Set wait timeout**: `SET GLOBAL wait_timeout = 300;` (kill idle connections after 5 min)<|im_end|>"),

    # 4498: ESLint config conflict between plugins
    _mt(4498, "Run the linter on my TypeScript project",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- ESLint configs with multiple plugins can conflict.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run eslint directly. (Risk: MEDIUM, Time: fast)\n"
        "Option B: Check .eslintrc for conflicts. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- run the linter and see the error.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Lint succeeds, or plugin resolution conflict.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "npx eslint src/ --ext .ts,.tsx"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ESLint couldn't determine the plugin \"@typescript-eslint\" uniquely.\n\n- /project/node_modules/@typescript-eslint/eslint-plugin (loaded in \".eslintrc.json\")\n- /project/node_modules/eslint-config-airbnb-typescript/node_modules/@typescript-eslint/eslint-plugin\n\nPlease remove the \"plugins\" from \".eslintrc.json\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Duplicate @typescript-eslint plugin --- installed at two levels in node_modules.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: present multiple deduplication approaches.\n\n"
        "ANSWER: ESLint found **duplicate** `@typescript-eslint` plugin installations --- one at the project level and one nested inside `eslint-config-airbnb-typescript`.\n\n**Fix:**\n1. Remove the duplicate: `npm dedupe`\n2. If that doesn't work, ensure consistent versions:\n```bash\nnpm ls @typescript-eslint/eslint-plugin\n# Check which versions are installed\nnpm install @typescript-eslint/eslint-plugin@latest\n```\n3. Or remove the explicit plugin from `.eslintrc.json` (the config already includes it):\n```json\n{\n  \"extends\": [\"airbnb-typescript\"],\n  // Remove: \"plugins\": [\"@typescript-eslint\"]\n}\n```<|im_end|>"),

    # 4499: Python subprocess hangs — deadlock on pipe
    _mt(4499, "My Python script hangs when running a subprocess",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- subprocess hangs often caused by pipe buffer deadlocks.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Reproduce the hang with a test script. (Risk: LOW, Time: fast)\n"
        "Option B: Review the subprocess code. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- reproduce the issue.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Pipe buffer fills up causing deadlock between parent and child.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"import subprocess; p = subprocess.Popen([\'python\', \'-c\', \'import sys; sys.stdout.write(\\\\\\\\\\"x\\\\\\\\\\" * 1000000)\'], stdout=subprocess.PIPE, stderr=subprocess.PIPE); stdout = p.stdout.read(); print(len(stdout))\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: (hangs for 30 seconds then timeout)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Prediction confirmed --- pipe buffer deadlock. Child blocks writing, parent blocks reading.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: explain the deadlock mechanism and provide safe alternatives.\n\n"
        "ANSWER: Your subprocess is **deadlocking** because the pipe buffer fills up. Here's what happens:\n\n1. Child writes large output to stdout\n2. Pipe buffer fills up (~65KB on most systems)\n3. Child blocks waiting for buffer to drain\n4. Parent blocks waiting for child to finish before reading\n5. **Deadlock** --- both sides waiting for each other\n\n**Fix --- use `communicate()` instead of reading pipes directly:**\n```python\nimport subprocess\np = subprocess.Popen(['python', 'script.py'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)\nstdout, stderr = p.communicate()  # Reads both pipes simultaneously\n```\n\nOr for simpler cases:\n```python\nresult = subprocess.run(['python', 'script.py'], capture_output=True, text=True)\nprint(result.stdout)\n```\n\n`subprocess.run()` and `.communicate()` handle pipe buffering correctly by reading stdout and stderr concurrently.<|im_end|>"),
]
