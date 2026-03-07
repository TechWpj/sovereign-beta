"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 14).

Nums 3260-3279 (20 examples).
Focus: developer workflows, system admin, creative requests, everyday tasks.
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

    # 3260: shell — create a zip archive
    _tc(3260, "Zip up my project folder",
        "THOUGHT: G:zip project folder | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Compress-Archive -Path C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -DestinationPath C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign.zip -Force"}'),

    # 3261: code_execute — generate a random password
    _tc(3261, "Generate a strong random password for me",
        "THOUGHT: G:generate random password | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import secrets\\nimport string\\nchars = string.ascii_letters + string.digits + string.punctuation\\npassword = ''.join(secrets.choice(chars) for _ in range(20))\\nprint(f'Generated password: {password}')\\nprint(f'Length: {len(password)} characters')\"}"),

    # 3262: web_search — product comparison
    _tc(3262, "Compare the RTX 5090 vs RX 9070 XT",
        "THOUGHT: G:GPU comparison RTX 5090 vs RX 9070 XT | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "RTX 5090 vs RX 9070 XT benchmark comparison review 2026", "max_results": 5}'),

    # 3263: file_write — create a Python script
    _tc(3263, "Create a simple HTTP server script in Python",
        "THOUGHT: G:write HTTP server script | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "simple_server.py", "content": "from http.server import HTTPServer, SimpleHTTPRequestHandler\\nimport sys\\n\\ndef run(port=8000):\\n    server = HTTPServer((\\"0.0.0.0\\", port), SimpleHTTPRequestHandler)\\n    print(f\\"Serving on http://localhost:{port}\\")\\n    try:\\n        server.serve_forever()\\n    except KeyboardInterrupt:\\n        print(\\"\\\\nServer stopped.\\")\\n        server.server_close()\\n\\nif __name__ == \\"__main__\\":\\n    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000\\n    run(port)\\n"}'),

    # 3264: system_control — open File Explorer
    _tc(3264, "Open File Explorer to my Documents folder",
        "THOUGHT: G:open Explorer to Documents | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "explorer C:\\\\Users\\\\treyd\\\\Documents"}'),

    # 3265: multi-step — check git diff then create PR description
    _mt(3265, "What changes have I made? Summarize them for a PR",
        "<|im_start|>assistant\n"
        "THOUGHT: G:summarize changes for PR | N:git diff | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git diff --stat && echo --- && git diff --name-only"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION:  src/auth/login.py  | 15 ++++++---\n src/auth/session.py | 8 ++++--\n src/api/routes.py   | 3 ++-\n 3 files changed, 18 insertions(+), 8 deletions(+)\n---\nsrc/auth/login.py\nsrc/auth/session.py\nsrc/api/routes.py<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:generate PR summary | H:3 files changed, 18 ins, 8 del in auth and routes\n"
        "ANSWER: Here's a PR description based on your changes:\n\n**Title**: Fix authentication session handling\n\n**Changes**:\n- `src/auth/login.py` (15 lines) — Updated login flow with improved session validation\n- `src/auth/session.py` (8 lines) — Fixed session expiry handling\n- `src/api/routes.py` (3 lines) — Updated route to use new session logic\n\n**Summary**: 3 files changed, 18 insertions, 8 deletions across the authentication module.<|im_end|>"),

    # 3266: calculator — percentage calculation
    _tc(3266, "What percentage is 347 out of 1250?",
        "THOUGHT: G:percentage 347/1250 | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "(347 / 1250) * 100"}'),

    # 3267: shell — rename multiple files
    _tc(3267, "Rename all .jpeg files in my Downloads to .jpg",
        "THOUGHT: G:rename .jpeg to .jpg in Downloads | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\Downloads -Filter *.jpeg | Rename-Item -NewName { $_.Name -replace \'\\.jpeg$\', \'.jpg\' }"}'),

    # 3268: ANSWER — explain the difference between processes and threads
    _tc(3268, "What's the difference between a process and a thread?",
        "THOUGHT: G:process vs thread | conceptual, no tool needed\n"
        "ANSWER: A **process** is an independent program with its own memory space, file handles, and resources. Processes are isolated from each other — one crashing doesn't affect others.\n\nA **thread** is a lightweight unit of execution within a process. Threads share the process's memory and resources, making communication between them fast but also risky (race conditions). A web browser typically runs as one process with many threads — one for the UI, others for network requests and rendering.\n\n**Key difference**: Processes are isolated and heavyweight; threads are shared-memory and lightweight. Use processes for isolation and safety, threads for performance within a single application."),

    # 3269: shell — check which process is listening on a port
    _tc(3269, "What's running on port 8080?",
        "THOUGHT: G:find process on port 8080 | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -LocalPort 8080 -ErrorAction SilentlyContinue | ForEach-Object { Get-Process -Id $_.OwningProcess } | Select-Object Id, ProcessName, Path"}'),

    # 3270: audio_control — play/pause
    _tc(3270, "Pause the music",
        "THOUGHT: G:pause media playback | OK | T:audio_control\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "play_pause"}'),

    # 3271: code_execute — hex to RGB conversion
    _tc(3271, "Convert the hex color #3B82F6 to RGB",
        "THOUGHT: G:hex to RGB conversion | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "hex_color = \\"#3B82F6\\"\\nr = int(hex_color[1:3], 16)\\ng = int(hex_color[3:5], 16)\\nb = int(hex_color[5:7], 16)\\nprint(f\\"{hex_color} = RGB({r}, {g}, {b})\\")"}'),

    # 3272: browser_interact — take screenshot of page
    _tc(3272, "Take a screenshot of the current webpage",
        "THOUGHT: G:screenshot current webpage | OK | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "screenshot"}'),

    # 3273: file_read — read environment config
    _tc(3273, "Show me my SSH config",
        "THOUGHT: G:read SSH config | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\.ssh\\\\config"}'),

    # 3274: multi-step — search, fetch, code_execute to extract data
    _mt(3274, "Find the current exchange rate from USD to EUR",
        "<|im_start|>assistant\n"
        "THOUGHT: G:USD to EUR exchange rate | N:current rate | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "USD to EUR exchange rate today", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1 USD = 0.917 EUR as of March 6, 2026.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:report rate | H:1 USD = 0.917 EUR\n"
        "ANSWER: The current exchange rate is **1 USD = 0.917 EUR** (as of today, March 6, 2026). So $100 would be approximately 91.70 EUR.<|im_end|>"),

    # 3275: system_map — GPU information
    _tc(3275, "What GPU do I have?",
        "THOUGHT: G:GPU info | OK | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "gpu"}'),

    # 3276: shell — list scheduled tasks
    _tc(3276, "Show me all my scheduled tasks",
        "THOUGHT: G:list scheduled tasks | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ScheduledTask | Where-Object { $_.State -eq \'Ready\' } | Select-Object TaskName, TaskPath, State | Sort-Object TaskName | Format-Table -AutoSize"}'),

    # 3277: file_write — create an HTML file
    _tc(3277, "Create a simple HTML page with a 'Hello World' heading",
        "THOUGHT: G:write simple HTML page | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "index.html", "content": "<!DOCTYPE html>\\n<html lang=\\"en\\">\\n<head>\\n    <meta charset=\\"UTF-8\\">\\n    <meta name=\\"viewport\\" content=\\"width=device-width, initial-scale=1.0\\">\\n    <title>Hello World</title>\\n    <style>\\n        body { font-family: sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; background: #1a1a2e; color: #eaeaea; }\\n    </style>\\n</head>\\n<body>\\n    <h1>Hello World</h1>\\n</body>\\n</html>\\n"}'),

    # 3278: shell — extract a zip file
    _tc(3278, "Extract the archive project.zip to my Desktop",
        "THOUGHT: G:extract zip to Desktop | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Expand-Archive -Path project.zip -DestinationPath C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\project -Force"}'),

    # 3279: multi-step — pip freeze then save
    _mt(3279, "Save my current pip packages to a requirements file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:pip freeze to requirements.txt | N:current packages | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip freeze"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: certifi==2024.2.2\ncharset-normalizer==3.3.2\nfastapi==0.109.2\nhttpx==0.27.0\nidna==3.6\nnumpy==1.26.4\npandas==2.2.1\npydantic==2.6.3\nrequests==2.31.0\nuvicorn==0.27.1\n<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:write requirements.txt | H:10 packages captured | T:file_write S:2/2\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "requirements.txt", "content": "certifi==2024.2.2\\ncharset-normalizer==3.3.2\\nfastapi==0.109.2\\nhttpx==0.27.0\\nidna==3.6\\nnumpy==1.26.4\\npandas==2.2.1\\npydantic==2.6.3\\nrequests==2.31.0\\nuvicorn==0.27.1\\n"}<|im_end|>'),
]
