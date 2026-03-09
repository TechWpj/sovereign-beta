"""Round 5 — Error Recovery SFT Examples (Batch 14).

Nums 4260-4279 (20 examples).
Focus: concurrent access errors, serialization failures, hardware limitations, recovery chains.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, mt as _mt


EXAMPLES: List[Dict] = [

    # 4260: code_execute — OverflowError with large numbers
    _mt(4260, "Calculate 10^10000",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- math exponentiation is deterministic.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute to compute 10**10000. (Risk: low, Time: fast)\n"
        "Option B: calculator tool. (Risk: may overflow, Time: fast)\n"
        "Selection: Option A --- code_execute handles arbitrary precision Python ints.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: A very large number, 1 followed by 10000 zeros. Output may be truncated.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "result = 10**10000\\nprint(result)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [WARNING] Output truncated: result is 10001 digits. First 100 digits: 1000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Prediction confirmed the value, but display was truncated as expected.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: 10^10000 is a number with **10,001 digits** — it's 1 followed by 10,000 zeros. Too large to display meaningfully. For context:\n- 10^80 ≈ atoms in the observable universe\n- 10^10000 is unimaginably larger than anything physical<|im_end|>"),

    # 4261: shell — scheduled task access denied
    _mt(4261, "Create a scheduled task to run my backup",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- scheduled task creation syntax is known.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Register-ScheduledTask via shell. (Risk: may need admin, Time: fast)\n"
        "Option B: schtasks.exe command line. (Risk: low, Time: fast)\n"
        "Selection: Option A --- PowerShell cmdlet is cleaner.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Task registration succeeds or fails if not elevated.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Register-ScheduledTask -TaskName \'NightlyBackup\' -Action (New-ScheduledTaskAction -Execute \'python\' -Argument \'backup.py\') -Trigger (New-ScheduledTaskTrigger -Daily -At 3am)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Register-ScheduledTask: Access is denied. You need administrator privileges to create tasks in the root folder.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Assumed current session had admin privileges; it does not.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Creating scheduled tasks requires administrator privileges. Alternatives:\n\n1. **Run PowerShell as Administrator** and retry\n2. **Use Task Scheduler GUI**: `taskschd.msc` (can create user-level tasks)\n3. **Use schtasks.exe** (sometimes works without elevation for user tasks):\n   ```\n   schtasks /create /tn \"NightlyBackup\" /tr \"python backup.py\" /sc daily /st 03:00\n   ```\n\nWhich approach would you like?<|im_end|>"),

    # 4262: web_fetch — chunked transfer encoding issue
    _mt(4262, "Download the streaming API response from our server",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- streaming endpoint behavior is unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch to download the endpoint. (Risk: streaming may not work, Time: fast)\n"
        "Option B: shell curl with streaming flags. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try the standard tool first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Either a full response or a streaming error.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.example.com/stream/events"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ChunkedEncodingError: Response ended prematurely. Received 2048 bytes of chunked transfer before connection was reset.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. web_fetch cannot handle streaming chunked responses; connection was reset mid-transfer.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use shell curl with streaming support. (Risk: low)\n"
        "Option B: Use code_execute with requests stream=True. (Risk: low)\n"
        "Selection: Option A --- curl handles chunked transfer natively.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: curl captures streaming response up to max-time limit.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "curl -sN https://api.example.com/stream/events --max-time 10 | Select-Object -First 20"}<|im_end|>'),

    # 4263: code_execute — pickle security warning
    _mt(4263, "Load the saved model from model_state.pkl",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- pickle loading is straightforward but has security risks.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with pickle.load. (Risk: arbitrary code execution risk, Time: fast)\n"
        "Option B: Check file metadata first, then load. (Risk: lower, Time: slower)\n"
        "Selection: Option A --- load and inspect the content.\n\n"
        "[INTEGRITY CHECK]\n"
        "Pickle files can execute arbitrary code. Should warn user about this.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File loads successfully, returning a model object or dict.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pickle\\nwith open(\'model_state.pkl\', \'rb\') as f:\\n    model = pickle.load(f)\\nprint(type(model))\\nprint(model)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [SECURITY WARNING] Loading pickle files can execute arbitrary code. File origin unverified. Proceed with caution.\n\n<class 'dict'>\n{'accuracy': 0.92, 'params': {...}}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- file contained a dict with model metrics.\n\n"
        "[INTEGRITY CHECK]\n"
        "Security warning is legitimate and must be relayed to user.\n\n"
        "ANSWER: Loaded `model_state.pkl` successfully — it contains a dictionary with `accuracy: 0.92` and model parameters.\n\n**Security note**: Pickle files can execute arbitrary code when loaded. Only load pickle files from trusted sources. For safer serialization, consider using JSON, `safetensors` (for ML models), or `torch.save()` with `weights_only=True`.<|im_end|>"),

    # 4264: shell — git commit with no staged changes
    _mt(4264, "Commit my changes",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- unknown whether user has staged changes.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: git commit directly. (Risk: may fail if nothing staged, Time: fast)\n"
        "Option B: git status first, then commit. (Risk: low, Time: slightly slower)\n"
        "Selection: Option A --- attempt commit, handle failure.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Commit succeeds or reports nothing to commit.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git commit -m \\"update features\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] On branch master\nnothing to commit, working tree clean<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Assumed there were staged changes; working tree is completely clean.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check git status for unstaged changes. (Risk: low)\n"
        "Option B: Report directly to user. (Risk: low)\n"
        "Selection: Option A --- verify if there are unstaged modifications.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: git status --short returns empty if truly clean.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git status --short"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: (empty output)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Confirmed --- working tree is completely clean.\n\n"
        "ANSWER: There are no changes to commit — your working tree is completely clean. All files match the latest commit. Make some changes first, then I can commit them.<|im_end|>"),

    # 4265: web_search — query too long
    _mt(4265, "Search for 'how to configure AMD Radeon RX 7900 XT with ROCm 7.1 on Windows 11 for llama.cpp with HIP backend targeting gfx1100 architecture with flash attention enabled and f16 KV cache'",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- very specific configuration question, need live search.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search with the full query. (Risk: may exceed length limit, Time: fast)\n"
        "Option B: Extract key terms and search. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try full query first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Search results about ROCm + llama.cpp setup.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "how to configure AMD Radeon RX 7900 XT with ROCm 7.1 on Windows 11 for llama.cpp with HIP backend targeting gfx1100 architecture with flash attention enabled and f16 KV cache"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Query too long: maximum 256 characters, received 164 words. Please shorten your query.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Query exceeded character limit. Must extract key terms.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Condense to essential keywords. (Risk: low)\n"
        "Option B: Split into multiple searches. (Risk: low)\n"
        "Selection: Option A --- single concise query covers the core topic.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Results about llama.cpp ROCm setup on gfx1100.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "llama.cpp ROCm HIP gfx1100 Windows flash attention setup"}<|im_end|>'),

    # 4266: file_delete — directory not empty
    _mt(4266, "Delete the old output folder",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- file_delete tool may not support directories.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_delete on the directory. (Risk: may fail for dirs, Time: fast)\n"
        "Option B: shell Remove-Item -Recurse. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try the dedicated tool first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Either deletes the folder or errors on directory handling.\n\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\output"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] IsADirectoryError: Cannot delete — path is a directory with 47 files. Use shell for recursive directory deletion.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. file_delete only handles individual files, not directories.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use shell to check size before deleting. (Risk: low)\n"
        "Option B: Delete immediately with Remove-Item -Recurse. (Risk: data loss if wrong path)\n"
        "Selection: Option A --- confirm contents before permanent deletion.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Directory info showing file count and total size.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$dir = \'C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\output\'; $count = (Get-ChildItem $dir -Recurse -File).Count; $size = (Get-ChildItem $dir -Recurse -File | Measure-Object Length -Sum).Sum; echo \\\"Directory contains $count files ($([math]::Round($size/1MB,1)) MB). Confirm deletion?\\\"" }<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Directory contains 47 files (23.5 MB). Confirm deletion?<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Got file count and size as expected.\n\n"
        "[INTEGRITY CHECK]\n"
        "Permanent deletion requires user confirmation.\n\n"
        "ANSWER: The `output` folder contains **47 files** (23.5 MB). Want me to delete the entire folder? This action is permanent.<|im_end|>"),

    # 4267: code_execute — pandas column not found
    _mt(4267, "Get the average salary from the employees.csv file",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- standard pandas operation, but column name is assumed.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read CSV and compute mean of 'salary' column. (Risk: column name may differ, Time: fast)\n"
        "Option B: Read CSV headers first, then compute. (Risk: low, Time: slightly slower)\n"
        "Selection: Option A --- try the obvious column name.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Average salary printed, or KeyError if column name is different.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'employees.csv\')\\nprint(f\\\"Average salary: ${df[\'salary\'].mean():,.2f}\\\")"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] KeyError: 'salary'. Available columns: ['Name', 'Department', 'Annual_Compensation', 'Start_Date']<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Column is named 'Annual_Compensation', not 'salary'.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Retry with correct column name. (Risk: low)\n"
        "Option B: Show all column stats. (Risk: low)\n"
        "Selection: Option A --- use the correct column and add summary stats.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Average, median, and range of Annual_Compensation.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'employees.csv\')\\nprint(f\\\"Average compensation: ${df[\'Annual_Compensation\'].mean():,.2f}\\\")\\nprint(f\\\"Median: ${df[\'Annual_Compensation\'].median():,.2f}\\\")\\nprint(f\\\"Range: ${df[\'Annual_Compensation\'].min():,.2f} - ${df[\'Annual_Compensation\'].max():,.2f}\\\")"}<|im_end|>'),

    # 4268: shell — pip install from requirements fails on one package
    _mt(4268, "Install all dependencies from requirements.txt",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- pip install -r is standard, but packages may fail.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: pip install -r requirements.txt. (Risk: some packages may need native deps, Time: moderate)\n"
        "Option B: Install packages one by one. (Risk: low, Time: slow)\n"
        "Selection: Option A --- batch install, handle failures.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Most packages install; native-dependency packages may fail.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install -r requirements.txt"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [PARTIAL ERROR] Successfully installed 23 packages.\nFailed to install 2:\n  - pyaudio==0.2.14: error building PortAudio (missing C compiler or headers)\n  - mysqlclient==2.2.1: error building wheel (missing mysql-config)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. 2 of 25 packages failed due to missing native build dependencies.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: **23 of 25 packages installed successfully.** Two failed because they need native build tools:\n\n1. **pyaudio** — needs PortAudio C headers. Fix: `pip install pipwin && pipwin install pyaudio`\n2. **mysqlclient** — needs MySQL development files. Fix: `pip install mysqlclient` after installing [MySQL Connector/C](https://dev.mysql.com/downloads/connector/c/), or use `pip install pymysql` as a pure-Python alternative.\n\nWant me to try the alternative installation methods?<|im_end|>"),

    # 4269: browser_interact — stale element reference
    _mt(4269, "Click the dropdown menu and select the third option",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- dropdown interaction may involve dynamic DOM.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Click dropdown, then click option. (Risk: DOM may change, Time: fast)\n"
        "Option B: Use select action directly. (Risk: low, Time: fast)\n"
        "Selection: Option A --- open dropdown first, then select.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Dropdown opens successfully.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "target": "dropdown-menu"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Clicked dropdown-menu. Menu expanded showing 5 options.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Dropdown opened as predicted.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Clicking option-3 selects the third item.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "target": "option-3"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] StaleElementReferenceError: Element 'option-3' is no longer attached to the DOM. The page content may have changed.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. DOM changed after dropdown opened; element reference went stale.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use select action with value index. (Risk: low)\n"
        "Option B: Re-open dropdown and click. (Risk: may stale again)\n"
        "Selection: Option A --- select action avoids stale references.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Select action picks the third item by value.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "select", "target": "dropdown-menu", "value": "3"}<|im_end|>'),

    # 4270: code_execute — AttributeError on None object
    _mt(4270, "Get the user's display name from the API response",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- API response structure is assumed.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Parse JSON and access user.display_name. (Risk: user may be null, Time: fast)\n"
        "Option B: Parse with null checks. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try direct access first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Display name string printed, or error if field missing.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\nresponse = json.loads(\'{\\\"user\\\": null}\')\\nprint(response[\\\"user\\\"][\\\"display_name\\\"])"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] TypeError: 'NoneType' object is not subscriptable<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. API returned null for user field; cannot subscript None.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Add null-safe access with .get(). (Risk: low)\n"
        "Option B: Return error message to user. (Risk: low)\n"
        "Selection: Option A --- handle gracefully with null checks.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Null check reports no user data.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\nresponse = json.loads(\'{\\\"user\\\": null}\')\\nuser = response.get(\\\"user\\\")\\nif user:\\n    print(f\\\"Display name: {user.get(\'display_name\', \'N/A\')}\\\")\\nelse:\\n    print(\\\"No user data returned — user may not exist or session may be expired.\\\")"}<|im_end|>'),

    # 4271: shell — symbolic link creation fails
    _mt(4271, "Create a shortcut to the project folder on my desktop",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- symlink creation syntax is known but may need elevation.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Create symbolic link with New-Item. (Risk: may need admin, Time: fast)\n"
        "Option B: Create .lnk shortcut with COM. (Risk: low, Time: fast)\n"
        "Selection: Option A --- symlinks are cleaner.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Symlink created or admin privilege error.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -ItemType SymbolicLink -Path C:\\\\Users\\\\treyd\\\\Desktop\\\\sovereign -Target C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] New-Item: Administrator privilege required for creating symbolic links.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Symlinks require admin elevation on Windows.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Create .lnk shortcut via WScript.Shell COM. (Risk: low)\n"
        "Option B: Ask user to run as admin. (Risk: low)\n"
        "Selection: Option A --- .lnk shortcuts work without elevation.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Desktop shortcut .lnk created successfully.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$shell = New-Object -ComObject WScript.Shell; $shortcut = $shell.CreateShortcut(\'C:\\\\Users\\\\treyd\\\\Desktop\\\\sovereign.lnk\'); $shortcut.TargetPath = \'C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\'; $shortcut.Save(); echo \'Created desktop shortcut to sovereign project\'"}<|im_end|>'),

    # 4272: web_fetch — content too large
    _mt(4272, "Fetch the full Wikipedia article on machine learning",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- Wikipedia article content is unknown and may be large.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the full article. (Risk: may be truncated, Time: fast)\n"
        "Option B: Use Wikipedia API for summary. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try full fetch first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Article content returned, possibly truncated if too large.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://en.wikipedia.org/wiki/Machine_learning"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [WARNING] Response size 450KB exceeds recommended 100KB. Content truncated to first 10,000 characters. The article has 15 major sections.\n\n# Machine Learning\nMachine learning (ML) is a subset of artificial intelligence...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Full article too large; only intro was returned.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use Wikipedia REST API for structured summary. (Risk: low)\n"
        "Option B: Fetch individual sections. (Risk: slow)\n"
        "Selection: Option A --- API provides clean, sized summary.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Structured JSON summary of the article.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://en.wikipedia.org/api/rest_v1/page/summary/Machine_learning"}<|im_end|>'),

    # 4273: code_execute — ImportError from relative import
    _mt(4273, "Test the utility functions in sovereign_titan/utils.py",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- import path may cause issues if not running from project root.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Import and call functions directly. (Risk: import path issues, Time: fast)\n"
        "Option B: Set sys.path first, then import. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try direct import.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Functions imported and tested, or ImportError.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from sovereign_titan.utils import sanitize_path, format_size\\nprint(sanitize_path(\'../../etc/passwd\'))\\nprint(format_size(1048576))"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ImportError: attempted relative import beyond top-level package. The module expects to be run from the project root.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Code execution context is not at project root; relative imports fail.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Set sys.path to project root, then import. (Risk: low)\n"
        "Option B: Use shell to run from project directory. (Risk: low)\n"
        "Selection: Option A --- fix sys.path in the same execution.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Import succeeds with corrected sys.path.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import sys\\nsys.path.insert(0, \'C:/Users/treyd/OneDrive/Desktop/sovereign\')\\nfrom sovereign_titan.utils import sanitize_path, format_size\\nprint(sanitize_path(\'../../etc/passwd\'))\\nprint(format_size(1048576))"}<|im_end|>'),

    # 4274: shell — git checkout blocked by uncommitted changes
    _mt(4274, "Switch to the develop branch",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- unknown whether there are uncommitted changes.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: git checkout develop directly. (Risk: may fail if dirty tree, Time: fast)\n"
        "Option B: Check status first, then checkout. (Risk: low, Time: slightly slower)\n"
        "Selection: Option A --- attempt checkout, handle failure.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Branch switches or reports dirty working tree.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git checkout develop"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] error: Your local changes to the following files would be overwritten by checkout:\n\tsovereign_titan/agents/react.py\n\tsovereign_titan/tools/shell_tool.py\nPlease commit your changes or stash them before you switch branches.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Two files have uncommitted changes that conflict with the develop branch.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Can't switch branches — you have uncommitted changes in 2 files that would be overwritten. Options:\n\n1. **Stash changes** (save for later):\n   ```\n   git stash && git checkout develop\n   ```\n2. **Commit changes** (save permanently):\n   ```\n   git add -A && git commit -m \"WIP\" && git checkout develop\n   ```\n3. **Discard changes** (lose them): `git checkout -- .` then switch\n\nWhich would you prefer?<|im_end|>"),

    # 4275: container — OOM killed
    _mt(4275, "Run the data processing container",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- container resource requirements are unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run container with default settings. (Risk: may OOM, Time: fast)\n"
        "Option B: Check image resource requirements first. (Risk: low, Time: slower)\n"
        "Selection: Option A --- run and handle resource issues.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Container starts and processes data, or crashes if memory insufficient.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "image": "data-processor:latest", "name": "processor"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Container exited with code 137 (OOMKilled). The container exceeded its memory limit of 512MB.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Container OOM-killed at 512MB default limit.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Restart with higher memory limit (2g). (Risk: low)\n"
        "Option B: Profile memory usage first. (Risk: low, Time: slow)\n"
        "Selection: Option A --- increase to 2GB and retry.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Container runs successfully with 2GB memory.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "image": "data-processor:latest", "name": "processor", "memory": "2g"}<|im_end|>'),

    # 4276: code_execute — PermissionError writing to protected dir
    _mt(4276, "Save the output to C:\\Windows\\output.txt",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- file writing is straightforward.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Write to C:\\Windows directly. (Risk: permission denied, Time: fast)\n"
        "Option B: Write to user directory instead. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt as requested.\n\n"
        "[INTEGRITY CHECK]\n"
        "C:\\Windows is a system-protected directory. Writing here will likely fail without admin.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: PermissionError due to protected system directory.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "with open(\'C:/Windows/output.txt\', \'w\') as f:\\n    f.write(\'Processing complete\')\\nprint(\'Saved to C:/Windows/output.txt\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] PermissionError: [Errno 13] Permission denied: 'C:/Windows/output.txt'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- system directory is write-protected.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Save to user Desktop instead. (Risk: low)\n"
        "Option B: Ask user to run as admin. (Risk: low)\n"
        "Selection: Option A --- user-writable location is more practical.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File saves to Desktop successfully.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import os\\npath = os.path.expanduser(\'~/Desktop/output.txt\')\\nwith open(path, \'w\') as f:\\n    f.write(\'Processing complete\')\\nprint(f\'Saved to {path}\')"}<|im_end|>'),

    # 4277: shell — dotnet command not found
    _mt(4277, "Build the .NET project",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- unknown whether .NET SDK is installed.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run dotnet build. (Risk: SDK may not be installed, Time: fast)\n"
        "Option B: Check if dotnet is installed first. (Risk: low, Time: slightly slower)\n"
        "Selection: Option A --- attempt build directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Build succeeds or dotnet command not found.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "dotnet build"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] dotnet: The term 'dotnet' is not recognized. .NET SDK is not installed.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. .NET SDK is not installed on this system.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The **.NET SDK** is not installed on your system. To install it:\n\n1. **winget**: `winget install Microsoft.DotNet.SDK.8`\n2. **Download**: https://dotnet.microsoft.com/download\n3. **Chocolatey**: `choco install dotnet-sdk`\n\nWhich installation method would you prefer?<|im_end|>"),

    # 4278: web_fetch — HTTP 503 Service Unavailable
    _mt(4278, "Check the status of our production API",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- live service status is unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fetch the health endpoint. (Risk: service may be down, Time: fast)\n"
        "Option B: Use shell curl for more control. (Risk: low, Time: fast)\n"
        "Selection: Option A --- health endpoint is the standard check.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: 200 OK with health status, or error response.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.production.company.com/health"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] HTTP 503 Service Unavailable. Response: {\"status\": \"maintenance\", \"estimated_return\": \"2024-03-06T15:00:00Z\", \"message\": \"Scheduled database migration in progress\"}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Service is in maintenance mode, not an unexpected outage.\n\n"
        "ANSWER: Your production API is currently **down for scheduled maintenance** — a database migration is in progress.\n\n- **Status**: Maintenance mode (503)\n- **Estimated return**: 15:00 UTC (3:00 PM)\n- **Reason**: Scheduled database migration\n\nThis appears to be planned downtime, not an outage. The API should be back online soon.<|im_end|>"),

    # 4279: code_execute — JSON serialization error
    _mt(4279, "Convert this Python object to JSON: datetime.now()",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- JSON serialization rules are well-known.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: json.dumps with datetime directly. (Risk: will fail, datetime not serializable, Time: fast)\n"
        "Option B: Convert to isoformat first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- demonstrate the error since user specifically asked about datetime.\n\n"
        "[INTEGRITY CHECK]\n"
        "datetime is not JSON-serializable natively. Should show the user the issue and solution.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: TypeError --- datetime is not JSON serializable.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\nfrom datetime import datetime\\ndata = {\\\"timestamp\\\": datetime.now(), \\\"status\\\": \\\"ok\\\"}\\nprint(json.dumps(data))"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] TypeError: Object of type datetime is not JSON serializable<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- datetime needs manual conversion.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Convert to isoformat string. (Risk: low)\n"
        "Option B: Write a custom JSON encoder. (Risk: low)\n"
        "Selection: Option A --- isoformat is the standard approach.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: JSON serialization succeeds with isoformat string.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\nfrom datetime import datetime\\ndata = {\\\"timestamp\\\": datetime.now().isoformat(), \\\"status\\\": \\\"ok\\\"}\\nprint(json.dumps(data, indent=2))"}<|im_end|>'),
]
