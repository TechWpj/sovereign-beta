"""Round 5 — Error Recovery SFT Examples (Batch 16).

Nums 4300-4319 (20 examples).
Focus: data corruption, API versioning, config errors, silent failures, validation.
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

    # 4300: code_execute — csv DictReader with wrong delimiter
    _mt(4300, "Parse the TSV file as CSV",
        "<|im_start|>assistant\n"
        "THOUGHT: G:parse TSV data | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import csv\\nwith open(\'data.tsv\') as f:\\n    reader = csv.DictReader(f)\\n    for row in reader:\\n        print(row)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: {'name\\tage\\tcity': 'Alice\\t30\\tNew York'}\n{'name\\tage\\tcity': 'Bob\\t25\\tLondon'}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:tabs not parsed — all data in one column | XX:code_execute(CSV default delimiter is comma, file uses tabs) | re-read with tab delimiter | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import csv\\nwith open(\'data.tsv\') as f:\\n    reader = csv.DictReader(f, delimiter=\'\\\\t\')\\n    for row in reader:\\n        print(row)"}<|im_end|>'),

    # 4301: shell — command output encoding issue
    _mt(4301, "Show my git log with emoji commits",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git log with emojis | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git log --oneline -10"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: abc1234 ??? fix: handle empty observation\ndef5678 ??? feat: add DAG executor\n9012345 ??? refactor: extract tool parser<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:emojis showing as ??? | XX:shell(console encoding doesn't support Unicode) | set UTF-8 output | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && [Console]::OutputEncoding = [Text.Encoding]::UTF8; git log --oneline -10"}<|im_end|>'),

    # 4302: web_fetch — API version mismatch
    _mt(4302, "Get user data from the v2 API",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch from API v2 | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.example.com/v2/users"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] HTTP 410 Gone. Response: {\"error\": \"API v2 has been deprecated. Please migrate to v3. Documentation: https://api.example.com/docs/migration-v3\"}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:API v2 deprecated | XX:web_fetch(410 Gone, need v3) | try v3 endpoint | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.example.com/v3/users"}<|im_end|>'),

    # 4303: code_execute — wrong data type for comparison
    _mt(4303, "Find values greater than 100 in the config",
        "<|im_start|>assistant\n"
        "THOUGHT: G:filter config values >100 | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "config = {\\\"timeout\\\": \\\"300\\\", \\\"retries\\\": \\\"5\\\", \\\"port\\\": \\\"8080\\\", \\\"debug\\\": \\\"true\\\"}\\nresults = {k: v for k, v in config.items() if v > 100}\\nprint(results)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] TypeError: '>' not supported between instances of 'str' and 'int'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:values are strings not ints | XX:code_execute(comparing string to int) | convert numeric values first | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "config = {\\\"timeout\\\": \\\"300\\\", \\\"retries\\\": \\\"5\\\", \\\"port\\\": \\\"8080\\\", \\\"debug\\\": \\\"true\\\"}\\nresults = {}\\nfor k, v in config.items():\\n    try:\\n        if int(v) > 100:\\n            results[k] = int(v)\\n    except ValueError:\\n        pass  # skip non-numeric values\\nprint(f\'Values > 100: {results}\')"}<|im_end|>'),

    # 4304: shell — git remote URL wrong protocol
    _mt(4304, "Push my changes to GitHub",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git push | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git push origin master"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] fatal: unable to access 'https://github.com/TechWpj/sovereign.git/': The requested URL returned error: 403<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:403 on HTTPS push | XX:shell(HTTPS requires token auth, may not be configured) | check remote and suggest SSH | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git remote -v"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: origin  https://github.com/TechWpj/sovereign.git (fetch)\norigin  https://github.com/TechWpj/sovereign.git (push)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:using HTTPS, need to switch to SSH or configure token | H:user has SSH keys set up\n"
        "ANSWER: Push failed with 403 — your remote is using HTTPS which requires a personal access token for authentication. Since you have SSH keys set up, switch to SSH:\n\n```\ngit remote set-url origin git@github.com:TechWpj/sovereign.git\n```\n\nThen retry the push. Want me to switch it?<|im_end|>"),

    # 4305: code_execute — writing binary data as text
    _mt(4305, "Read an image file and show its metadata",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read image metadata | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "with open(\'photo.jpg\') as f:\\n    data = f.read()\\nprint(f\'Size: {len(data)} bytes\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] UnicodeDecodeError: 'charmap' codec can't decode byte 0x90 in position 2: character maps to <undefined><|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:opened binary file in text mode | XX:code_execute(JPEG is binary, not text) | open in binary mode | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "with open(\'photo.jpg\', \'rb\') as f:\\n    data = f.read()\\nprint(f\'Size: {len(data)} bytes ({len(data)/1024:.1f} KB)\')\\nprint(f\'Format: JPEG\' if data[:2] == b\'\\\\xff\\\\xd8\' else \'Unknown\')\\ntry:\\n    from PIL import Image\\n    img = Image.open(\'photo.jpg\')\\n    print(f\'Dimensions: {img.size}\')\\n    print(f\'Mode: {img.mode}\')\\nexcept ImportError:\\n    print(\'(PIL not available for detailed metadata)\')"}<|im_end|>'),

    # 4306: shell — npm run build fails
    _mt(4306, "Build the production frontend",
        "<|im_start|>assistant\n"
        "THOUGHT: G:production build | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "npm run build"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Error: Cannot find module 'react-scripts'\nRequire stack:\n  node_modules/.bin/react-scripts<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:react-scripts not found | XX:shell(node_modules may be corrupted or incomplete) | reinstall deps | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Remove-Item node_modules -Recurse -Force -ErrorAction SilentlyContinue; npm install && npm run build"}<|im_end|>'),

    # 4307: web_fetch — received XML instead of JSON
    _mt(4307, "Get data from the SOAP web service",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch web service data | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://legacy.example.com/service/data"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [WARNING] Response is XML (text/xml), not JSON:\n<?xml version=\"1.0\"?>\n<response><status>OK</status><data><item id=\"1\"><name>Widget</name></item></data></response><|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:XML response from SOAP service | H:need to parse XML | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import xml.etree.ElementTree as ET\\nxml_data = \'<?xml version=\\\"1.0\\\"?><response><status>OK</status><data><item id=\\\"1\\\"><name>Widget</name></item></data></response>\'\\nroot = ET.fromstring(xml_data)\\nprint(f\'Status: {root.find(\\\"status\\\").text}\')\\nfor item in root.findall(\\\".//item\\\"):\\n    print(f\'Item {item.get(\\\"id\\\")}: {item.find(\\\"name\\\").text}\')"}<|im_end|>'),

    # 4308: code_execute — regex catastrophic backtracking
    _mt(4308, "Validate this email with a comprehensive regex",
        "<|im_start|>assistant\n"
        "THOUGHT: G:email validation | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re\\npattern = r\'^([a-zA-Z0-9]+)+@([a-zA-Z0-9]+)+\\\\.([a-zA-Z]{2,})$\'\\nemail = \'aaaaaaaaaaaaaaaaaaaaaaaa@b\'\\nresult = re.match(pattern, email)\\nprint(f\'Valid: {bool(result)}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ExecutionTimeout: Code execution exceeded 30-second time limit. The regex pattern may be causing catastrophic backtracking.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:regex catastrophic backtracking | XX:code_execute(nested quantifiers ([a-z]+)+ cause exponential time) | fix regex | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re\\n# Fixed: remove nested quantifiers\\npattern = r\'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\\\.[a-zA-Z]{2,}$\'\\nemail = \'aaaaaaaaaaaaaaaaaaaaaaaa@b\'\\nresult = re.match(pattern, email)\\nprint(f\'Valid: {bool(result)}\')"}<|im_end|>'),

    # 4309: shell — Python path confusion
    _mt(4309, "Run the test suite",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run tests | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && pytest tests/ -x -q"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ERROR collecting tests/test_react.py\nModuleNotFoundError: No module named 'sovereign_titan'\nhint: make sure your test paths are correct<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:module not found during test collection | XX:shell(package not installed in development mode) | install editable | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && pip install -e . -q && pytest tests/ -x -q"}<|im_end|>'),

    # 4310: code_execute — empty file read
    _mt(4310, "Analyze the contents of output.log",
        "<|im_start|>assistant\n"
        "THOUGHT: G:analyze log file | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "with open(\'output.log\') as f:\\n    lines = f.readlines()\\nprint(f\'Total lines: {len(lines)}\')\\nerrors = [l for l in lines if \'ERROR\' in l]\\nprint(f\'Errors: {len(errors)}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Total lines: 0\nErrors: 0<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:file is empty | H:0 lines, nothing to analyze\n"
        "ANSWER: The file `output.log` is **empty** — it contains no content. This could mean:\n1. The logging hasn't started yet\n2. The log was recently rotated/cleared\n3. The application isn't configured to write to this file\n\nCheck if the application is running and configured to log to this specific file.<|im_end|>"),

    # 4311: shell — zip command not found
    _mt(4311, "Compress these files into an archive",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create zip archive | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "zip -r archive.zip sovereign_titan/ tests/"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] zip: The term 'zip' is not recognized. Linux zip command is not available on Windows.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Linux zip not on Windows | XX:shell(wrong OS command) | use PowerShell Compress-Archive | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && Compress-Archive -Path sovereign_titan, tests -DestinationPath archive.zip -Force && echo \\\"Created archive.zip: $((Get-Item archive.zip).Length/1MB) MB\\\"" }<|im_end|>'),

    # 4312: web_search — results from wrong context
    _mt(4312, "Search for 'Python flask session management'",
        "<|im_start|>assistant\n"
        "THOUGHT: G:Flask session docs | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Python flask session management"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Results:\n1. 'Flask Sessions - W3Schools' (outdated, Flask 1.x examples)\n2. 'Python Flask Session Tutorial - 2019' (old version)\n3. 'Flask Documentation - Sessions' - flask.palletsprojects.com<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:first 2 results are outdated | H:official docs (#3) is best source | fetch it | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://flask.palletsprojects.com/en/latest/quickstart/#sessions"}<|im_end|>'),

    # 4313: code_execute — attempting to modify immutable tuple
    _mt(4313, "Change the second element of (1, 2, 3) to 5",
        "<|im_start|>assistant\n"
        "THOUGHT: G:modify tuple element | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "data = (1, 2, 3)\\ndata[1] = 5\\nprint(data)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] TypeError: 'tuple' object does not support item assignment<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:tuples are immutable | XX:code_execute(can't modify tuple in-place) | convert to list or create new tuple | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "data = (1, 2, 3)\\n# Tuples are immutable — create a new one\\nresult = data[:1] + (5,) + data[2:]\\nprint(f\'Original: {data}\')\\nprint(f\'Modified: {result}\')"}<|im_end|>'),

    # 4314: shell — rsync not available on Windows
    _mt(4314, "Sync my project files to the backup drive",
        "<|im_start|>assistant\n"
        "THOUGHT: G:sync files to backup | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "rsync -avz C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\ D:\\\\backup\\\\sovereign\\\\"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] rsync: The term 'rsync' is not recognized. rsync is a Linux utility not available on Windows by default.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:rsync not on Windows | XX:shell(Linux tool) | use robocopy (Windows equivalent) | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "robocopy C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign D:\\\\backup\\\\sovereign /MIR /XD __pycache__ .git node_modules /NJH /NJS /NDL /NC /NS"}<|im_end|>'),

    # 4315: container — image not found locally or remotely
    _mt(4315, "Run my custom app container",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run custom container | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "image": "myapp:v2.0", "name": "my-app"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Unable to find image 'myapp:v2.0' locally. Error response from daemon: pull access denied, repository does not exist or may require authentication.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:image not found | XX:container_control(image doesn't exist locally or on Docker Hub) | check available local images | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker images --format \'{{.Repository}}:{{.Tag}} ({{.Size}})\' | Select-String \'myapp\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: myapp:v1.0 (250MB)\nmyapp:latest (280MB)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:v2.0 doesn't exist but v1.0 and latest do | inform user\n"
        "ANSWER: Image `myapp:v2.0` doesn't exist. Available versions:\n- `myapp:v1.0` (250 MB)\n- `myapp:latest` (280 MB)\n\nDo you want to:\n1. Run `myapp:latest` instead?\n2. Build v2.0 from a Dockerfile?\n3. Pull from a specific registry?<|im_end|>"),

    # 4316: code_execute — pandas read wrong sheet name
    _mt(4316, "Read the 'Sales' sheet from the Excel file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read Excel Sales sheet | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_excel(\'report.xlsx\', sheet_name=\'Sales\')\\nprint(df.head())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ValueError: Worksheet named 'Sales' not found. Available sheets: ['2024 Sales', 'Returns', 'Inventory']<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:sheet name is '2024 Sales' not 'Sales' | XX:code_execute(wrong sheet name) | use correct name | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_excel(\'report.xlsx\', sheet_name=\'2024 Sales\')\\nprint(df.head())\\nprint(f\'\\\\nRows: {len(df)}, Columns: {len(df.columns)}\')"}<|im_end|>'),

    # 4317: shell — Python script with wrong shebang
    _mt(4317, "Run the automation script",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run automation script | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\automate.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Windows cannot find '/usr/bin/env python3'. The script has a Unix shebang line that Windows doesn't understand.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Unix shebang not recognized on Windows | XX:shell(Windows doesn't process #!/usr/bin/env) | invoke with python explicitly | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\automate.py"}<|im_end|>'),

    # 4318: web_fetch — response has BOM character
    _mt(4318, "Parse the JSON response from the legacy API",
        "<|im_start|>assistant\n"
        "THOUGHT: G:parse JSON from legacy API | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://legacy.example.com/api/data"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [WARNING] Response contains UTF-8 BOM (byte order mark). Raw starts with: \\xef\\xbb\\xbf{\"data\": [1, 2, 3]}\nJSON parse failed due to BOM prefix.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:UTF-8 BOM breaking JSON parsing | XX:web_fetch(BOM prefix interferes) | strip BOM and parse | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\nraw = \'\\\\xef\\\\xbb\\\\xbf{\\\"data\\\": [1, 2, 3]}\'\\n# Strip BOM if present\\nclean = raw.encode().decode(\'utf-8-sig\')\\ndata = json.loads(clean)\\nprint(data)"}<|im_end|>'),

    # 4319: code_execute — f-string with backslash
    _mt(4319, "Print a formatted path with backslashes",
        "<|im_start|>assistant\n"
        "THOUGHT: G:print formatted path | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "path = \'C:\\\\Users\\\\treyd\'\\nprint(f\'Path: {path.replace(\\\"/\\\", \\\"\\\\\\\\\\\")}\')\\n"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] SyntaxError: f-string expression part cannot include a backslash<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:backslash not allowed in f-string expression | XX:code_execute(Python limitation) | assign to variable first | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "path = \'C:/Users/treyd\'\\nwin_path = path.replace(\'/\', \\'\\\\\\\\\\')\\nprint(f\'Path: {win_path}\')"}<|im_end|>'),
]
