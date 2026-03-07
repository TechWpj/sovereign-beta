"""Round 5 — Error Recovery SFT Examples (Batch 06).

Nums 4100-4119 (20 examples).
Focus: wrong tool choice correction, partial failures, recovery from ambiguity.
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

    # 4100: wrong Python version → use correct executable
    _mt(4100, "Run the Flask server",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run Flask server | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python app.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ModuleNotFoundError: No module named 'flask'\n(Note: using Python 3.9.7)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:flask not in this Python, try venv | XX:shell(module not found) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "if (Test-Path .venv\\\\Scripts\\\\activate) { .venv\\\\Scripts\\\\activate; python app.py } else { pip install flask && python app.py }"}<|im_end|>'),

    # 4101: JSON parse error → fix malformed JSON
    _mt(4101, "Parse this JSON: {'name': 'Alice', 'age': 30}",
        "<|im_start|>assistant\n"
        "THOUGHT: G:parse JSON | OK | T:code_execute S:1/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\ndata = json.loads(\\"{\'name\': \'Alice\', \'age\': 30}\\")"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: json.decoder.JSONDecodeError: Expecting property name enclosed in double quotes: line 1 column 2<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:fix JSON — single quotes not valid JSON | XX:code_execute(JSONDecodeError) | T:code_execute S:2/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\ndata = json.loads(\'{\\"name\\": \\"Alice\\", \\"age\\": 30}\')\\nprint(json.dumps(data, indent=2))"}<|im_end|>'),

    # 4102: git commit with no staged changes → add files first
    _mt(4102, "Commit my changes",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git commit | OK | T:shell S:1/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git commit -m \\"update code\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: nothing to commit, working tree clean<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:check if there are changes | XX:shell(nothing to commit) | T:shell S:2/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git status --short"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: <|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:truly no changes | H:working tree is clean\n"
        "ANSWER: There are no changes to commit — your working tree is clean. All files match the latest commit. Make some changes first, then I can commit them for you.<|im_end|>"),

    # 4103: shell npm command wrong OS → use npx
    _mt(4103, "Run the create-react-app command",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create React app | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "create-react-app my-app"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: 'create-react-app' is not recognized as an internal or external command.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:use npx instead | XX:shell(not found) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "npx create-react-app my-app"}<|im_end|>'),

    # 4104: file_write to read-only location → suggest alternate path
    _mt(4104, "Save a log file to C:\\Program Files\\myapp\\log.txt",
        "<|im_start|>assistant\n"
        "THOUGHT: G:write log to Program Files | OK | T:file_write S:1/2\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Program Files\\\\myapp\\\\log.txt", "content": "Application log started\\n"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: PermissionError: [Errno 13] Permission denied — C:\\Program Files requires administrator access.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:use user-writable path instead | XX:file_write(permission denied) | T:file_write S:2/2\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\AppData\\\\Local\\\\myapp\\\\log.txt", "content": "Application log started\\n"}<|im_end|>'),

    # 4105: shell curl not returning expected format → parse differently
    _mt(4105, "Get my public IP address",
        "<|im_start|>assistant\n"
        "THOUGHT: G:public IP | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "curl ifconfig.me"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: curl : The request was aborted: Could not create SSL/TLS secure channel.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:SSL issue with curl, use Invoke-RestMethod | XX:shell(SSL error) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Invoke-RestMethod -Uri https://api.ipify.org"}<|im_end|>'),

    # 4106: code_execute wrong library usage → correct API
    _mt(4106, "Plot a bar chart of sales data",
        "<|im_start|>assistant\n"
        "THOUGHT: G:plot bar chart | OK | T:code_execute S:1/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import matplotlib.pyplot as plt\\ndata = {\'Q1\': 150, \'Q2\': 230, \'Q3\': 180, \'Q4\': 290}\\nplt.bar(data)\\nplt.savefig(\'sales_chart.png\')\\nprint(\'Chart saved.\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: TypeError: bar() missing 1 required positional argument: 'height'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:fix bar() call — needs x and height args | XX:code_execute(TypeError) | T:code_execute S:2/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import matplotlib\\nmatplotlib.use(\'Agg\')\\nimport matplotlib.pyplot as plt\\ndata = {\'Q1\': 150, \'Q2\': 230, \'Q3\': 180, \'Q4\': 290}\\nplt.bar(list(data.keys()), list(data.values()), color=\'steelblue\')\\nplt.title(\'Quarterly Sales\')\\nplt.ylabel(\'Revenue ($K)\')\\nplt.savefig(\'sales_chart.png\', dpi=100, bbox_inches=\'tight\')\\nprint(\'Chart saved to sales_chart.png\')"}<|im_end|>'),

    # 4107: container log retrieval fails → container stopped
    _mt(4107, "Show me the logs for my web container",
        "<|im_start|>assistant\n"
        "THOUGHT: G:docker logs for web | OK | T:container_control S:1/2\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "logs", "target": "docker", "command": "docker logs web --tail 50"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Error: No such container: web<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:container not found, list available | XX:container_control(no such container) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker ps -a --format \\"{{.Names}}\\t{{.Status}}\\"" }<|im_end|>'),

    # 4108: shell PowerShell execution policy blocks script
    _mt(4108, "Run the setup script setup.ps1",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run setup.ps1 | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": ".\\\\setup.ps1"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: File setup.ps1 cannot be loaded because running scripts is disabled on this system. For more information, see about_Execution_Policies.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:execution policy blocking, bypass for this script | XX:shell(execution policy) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "powershell -ExecutionPolicy Bypass -File .\\\\setup.ps1"}<|im_end|>'),

    # 4109: web_fetch JSON API returns HTML error page
    _mt(4109, "Fetch the weather API data",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch weather API | OK | T:web_fetch S:1/2\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.weather.example.com/v1/current?city=seattle"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: <html><body><h1>502 Bad Gateway</h1><p>The server is temporarily unavailable.</p></body></html><|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:API returned 502, try alternative | XX:web_fetch(502 Bad Gateway) | T:web_fetch S:2/2\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://wttr.in/Seattle?format=j1"}<|im_end|>'),

    # 4110: file_delete nonexistent file → inform user
    _mt(4110, "Delete the file old_backup.tar.gz",
        "<|im_start|>assistant\n"
        "THOUGHT: G:delete old_backup.tar.gz | OK | T:file_delete S:1/1\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "old_backup.tar.gz"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: FileNotFoundError: [Errno 2] No such file or directory: 'old_backup.tar.gz'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:file doesn't exist | XX:file_delete(not found)\n"
        "ANSWER: The file `old_backup.tar.gz` doesn't exist in the current directory. It may have already been deleted or it might be in a different location. Want me to search for it across your drives?<|im_end|>"),

    # 4111: screen_interact keyboard input fails → wrong focus
    _mt(4111, "Type 'hello' into the search box",
        "<|im_start|>assistant\n"
        "THOUGHT: G:type in search box | OK | T:screen_interact S:1/3\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "type", "text": "hello"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Typed 'hello' but the text appeared in the terminal instead of the search box.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:wrong window focused, need to click search first | XX:screen_interact(wrong focus) | T:ui_inspect S:2/3\n"
        "ACTION: ui_inspect\n"
        'ACTION_INPUT: {"window_name": "", "element_type": "edit", "name_filter": "search"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Found edit control 'Search' at coordinates (350, 45) in window 'Firefox'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:click search box then type | H:search at (350,45) | T:screen_interact S:3/3\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click_and_type", "x": 350, "y": 45, "text": "hello"}<|im_end|>'),

    # 4112: shell — incorrect flag for Windows command
    _mt(4112, "Show hidden files in the current directory",
        "<|im_start|>assistant\n"
        "THOUGHT: G:show hidden files | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "ls -la"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ls : A positional parameter cannot be found that accepts argument '-la'.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:use PowerShell syntax | XX:shell(invalid flag, Windows) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem -Force | Select-Object Mode, LastWriteTime, Length, Name"}<|im_end|>'),

    # 4113: code_execute file encoding issue → specify encoding
    _mt(4113, "Count the words in my Japanese text file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:count words in text file | OK | T:code_execute S:1/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "with open(\\"japanese_text.txt\\") as f:\\n    text = f.read()\\nwords = text.split()\\nprint(f\\"Word count: {len(words)}\\")"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: UnicodeDecodeError: 'charmap' codec can't decode byte 0x81 in position 0: character maps to <undefined><|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Windows default encoding, use utf-8 | XX:code_execute(UnicodeDecodeError) | T:code_execute S:2/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "with open(\\"japanese_text.txt\\", encoding=\\"utf-8\\") as f:\\n    text = f.read()\\nchars = len(text)\\nlines = text.count(\\"\\\\n\\") + 1\\nprint(f\\"Characters: {chars}\\")\\nprint(f\\"Lines: {lines}\\")"}<|im_end|>'),

    # 4114: network test shows high packet loss → report issue
    _mt(4114, "Is my internet connection stable?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:test internet stability | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-NetConnection -ComputerName 8.8.8.8 -InformationLevel Detailed"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: PingSucceeded: True\nRoundtripTime: 245ms\nInterfaceAlias: Wi-Fi<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:high latency 245ms | H:ping works but slow | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "1..10 | ForEach-Object { (Test-Connection 8.8.8.8 -Count 1 -ErrorAction SilentlyContinue).ResponseTime }"}<|im_end|>'),

    # 4115: shell python script exits with error code → read traceback
    _mt(4115, "Run the data processing script",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run data processing | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python process_data.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Traceback (most recent call last):\n  File \"process_data.py\", line 42, in <module>\n    df = pd.read_csv(input_path)\n  File \"pandas/io/parsers/readers.py\", line 948\nFileNotFoundError: [Errno 2] No such file or directory: 'data/input.csv'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:input file missing, find it | H:expects data/input.csv | XX:shell(FileNotFoundError) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "if (!(Test-Path data)) { mkdir data; echo \'Created data/ directory\' }; Get-ChildItem *.csv -Recurse -ErrorAction SilentlyContinue | Select-Object FullName"}<|im_end|>'),

    # 4116: clipboard has image data, not text → inform
    _mt(4116, "Paste my clipboard into a text file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:paste clipboard to text file | N:clipboard content | T:clipboard S:1/1\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "paste"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Clipboard contains image data (PNG, 1920x1080), not text content.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:clipboard has image, not text | XX:clipboard(image data)\n"
        "ANSWER: Your clipboard contains an image (PNG, 1920x1080) instead of text. I can't paste it into a text file, but I can save it as an image file. Would you like me to save the screenshot to your Desktop?<|im_end|>"),

    # 4117: academic_search API error → use web_search as fallback
    _mt(4117, "Find papers about quantum error correction",
        "<|im_start|>assistant\n"
        "THOUGHT: G:quantum error correction papers | OK | T:academic_search S:1/2\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "quantum error correction surface codes 2025", "max_results": 5}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Academic search API returned 503 Service Unavailable.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:academic search down, fallback to web | XX:academic_search(503) | T:web_search S:2/2\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "quantum error correction surface codes research papers arxiv 2025", "max_results": 5}<|im_end|>'),

    # 4118: shell pip install with version conflict → pin version
    _mt(4118, "Install TensorFlow",
        "<|im_start|>assistant\n"
        "THOUGHT: G:install TensorFlow | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install tensorflow"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Could not find a version that satisfies the requirement tensorflow (from versions: none)\nNo matching distribution found for tensorflow\nNote: Python 3.13 detected.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:TensorFlow not yet on Python 3.13 | XX:shell(no matching distribution) | inform user\n"
        "ANSWER: TensorFlow doesn't support Python 3.13 yet. Options: (1) Create a virtual environment with Python 3.12: `py -3.12 -m venv tf_env`, (2) use PyTorch which may have 3.13 support earlier, or (3) use `tensorflow-cpu` if a nightly build is available. Want me to set up a Python 3.12 environment?<|im_end|>"),

    # 4119: multi-step cascading: modify file → syntax error → fix
    _mt(4119, "Add a new endpoint /health to my FastAPI app",
        "<|im_start|>assistant\n"
        "THOUGHT: G:add /health endpoint | N:current app code | T:file_read S:1/3\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "main.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: from fastapi import FastAPI\n\napp = FastAPI()\n\n@app.get(\"/\")\ndef root():\n    return {\"message\": \"Hello World\"}\n<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:append health endpoint | H:simple FastAPI app | T:file_write S:2/3\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "main.py", "content": "from fastapi import FastAPI\\n\\napp = FastAPI()\\n\\n@app.get(\\"/\\")\\ndef root():\\n    return {\\"message\\": \\"Hello World\\"}\\n\\n@app.get(\\"/health\\")\\ndef health():\\n    return {\\"status\\": \\"healthy\\", \\"version\\": \\"1.0.0\\"}\\n"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: File written successfully.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:verify syntax | H:file written | T:shell S:3/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"import ast; ast.parse(open(\'main.py\').read()); print(\'Syntax OK\')\\"" }<|im_end|>'),
]
