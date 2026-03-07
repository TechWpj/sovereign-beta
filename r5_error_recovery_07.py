"""Round 5 — Error Recovery SFT Examples (Batch 07).

Nums 4120-4139 (20 examples).
Focus: multi-tool fallback chains, graceful degradation, user communication on failure.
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

    # 4120: pip install wrong package name → search and correct
    _mt(4120, "Install the pillow image library",
        "<|im_start|>assistant\n"
        "THOUGHT: G:install pillow | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install PIL"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Could not find a version that satisfies the requirement PIL\nERROR: No matching distribution found for PIL<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:PIL is the old name, package is Pillow | XX:shell(wrong package name) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install Pillow"}<|im_end|>'),

    # 4121: git push when not on a branch → checkout first
    _mt(4121, "Push my code to GitHub",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git push | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git push origin HEAD"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: fatal: You are not currently on a branch.\nTo push the history leading to the current (detached HEAD) state, use:\n    git push origin HEAD:<name-of-remote-branch><|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:detached HEAD | XX:shell(not on branch) | check current state | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git branch -a && echo --- && git log --oneline -3"}<|im_end|>'),

    # 4122: shell wget not found → use Invoke-WebRequest
    _mt(4122, "Download a file from https://example.com/data.csv",
        "<|im_start|>assistant\n"
        "THOUGHT: G:download file | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "wget https://example.com/data.csv -O data.csv"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: wget : The term 'wget' is not recognized. In PowerShell, use Invoke-WebRequest instead.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:use Invoke-WebRequest for Windows | XX:shell(wget not found) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Invoke-WebRequest -Uri https://example.com/data.csv -OutFile data.csv"}<|im_end|>'),

    # 4123: code_execute division produces unexpected result → explain
    _mt(4123, "What's 7 divided by 2?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:7 / 2 | OK | T:calculator S:1/1\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "7 // 2"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 3<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:used integer division by mistake | H:7//2=3 but user likely wanted 3.5 | XX:calculator(wrong operator)\n"
        "ANSWER: I used integer division (`//`) which gives 3. The actual result is **7 / 2 = 3.5**. I should have used regular division. Apologies for the confusion.<|im_end|>"),

    # 4124: shell mkdir fails — path exists → inform user
    _mt(4124, "Create a new project directory called myproject",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create myproject dir | OK | T:shell S:1/1\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "mkdir myproject"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: mkdir : An item with the specified name C:\\Users\\treyd\\myproject already exists.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:dir already exists | XX:shell(already exists)\n"
        "ANSWER: The directory `myproject` already exists. Would you like me to: (1) use the existing directory, (2) create `myproject-2` instead, or (3) clear the existing directory and start fresh?<|im_end|>"),

    # 4125: container_control wrong container name → list and suggest
    _mt(4125, "Stop the api container",
        "<|im_start|>assistant\n"
        "THOUGHT: G:stop api container | OK | T:container_control S:1/2\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "stop", "target": "docker", "command": "docker stop api"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Error response from daemon: No such container: api<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:wrong container name, list available | XX:container_control(not found) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker ps --format \\"{{.Names}}\\" | Sort-Object"}<|im_end|>'),

    # 4126: web_fetch returns compressed data → decode
    _mt(4126, "Fetch data from this API endpoint",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch API data | OK | T:web_fetch S:1/2\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.example.com/v1/data"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Unable to decode response. Content-Encoding is 'br' (Brotli) and decoder is not available.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Brotli encoding issue, use shell with curl | XX:web_fetch(decoder unavailable) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Invoke-RestMethod -Uri https://api.example.com/v1/data -Headers @{\'Accept-Encoding\'=\'gzip, deflate\'}"}<|im_end|>'),

    # 4127: code_execute recursion too deep → iterative approach
    _mt(4127, "Calculate the factorial of 10000",
        "<|im_start|>assistant\n"
        "THOUGHT: G:factorial of 10000 | OK | T:code_execute S:1/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def factorial(n):\\n    if n <= 1: return 1\\n    return n * factorial(n-1)\\nprint(factorial(10000))"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: RecursionError: maximum recursion depth exceeded in comparison<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:recursion limit hit, use math.factorial | XX:code_execute(RecursionError) | T:code_execute S:2/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import math\\nresult = math.factorial(10000)\\ndigits = len(str(result))\\nprint(f\\"10000! has {digits} digits\\")\\nprint(f\\"First 50 digits: {str(result)[:50]}...\\")\\nprint(f\\"Last 50 digits: ...{str(result)[-50:]}\\")"}<|im_end|>'),

    # 4128: shell tar not recognized → use Expand-Archive
    _mt(4128, "Extract this .tar.gz file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:extract tar.gz | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "tar -xzf archive.tar.gz"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: tar : The term 'tar' is not recognized as the name of a cmdlet.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:tar not available on this Windows version | XX:shell(tar not found) | T:code_execute S:2/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import tarfile\\nwith tarfile.open(\\"archive.tar.gz\\", \\"r:gz\\") as tar:\\n    tar.extractall()\\n    members = tar.getnames()\\nprint(f\\"Extracted {len(members)} files\\")\\nfor m in members[:10]:\\n    print(f\\"  {m}\\")"}<|im_end|>'),

    # 4129: file_read path with spaces → proper quoting
    _mt(4129, "Read the file My Documents/project notes.txt",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read file with spaces in name | OK | T:file_read S:1/2\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "My Documents/project notes.txt"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: FileNotFoundError: [Errno 2] No such file or directory: 'My Documents/project notes.txt'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:wrong path, try full path | XX:file_read(not found) | T:file_read S:2/2\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Documents\\\\project notes.txt"}<|im_end|>'),

    # 4130: shell service restart fails → check dependencies
    _mt(4130, "Restart the nginx service",
        "<|im_start|>assistant\n"
        "THOUGHT: G:restart nginx | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Restart-Service nginx"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Restart-Service : Cannot find any service with service name 'nginx'.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:nginx not a Windows service, likely Docker or manual | XX:shell(service not found) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker ps --filter name=nginx --format \\"{{.Names}} {{.Status}}\\" 2>$null; Get-Process nginx -ErrorAction SilentlyContinue"}<|im_end|>'),

    # 4131: browser_interact element not interactable → wait and retry
    _mt(4131, "Click the Accept Cookies button",
        "<|im_start|>assistant\n"
        "THOUGHT: G:click cookie button | OK | T:browser_interact S:1/2\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "button.accept-cookies, #accept-cookies, [data-testid=cookie-accept]"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Element is not interactable. The element may be obscured by an overlay or not yet visible.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:element obscured, try waiting then broader selector | XX:browser_interact(not interactable) | T:browser_interact S:2/2\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "button:has-text(Accept), button:has-text(Got it), button:has-text(OK), .cookie-consent button", "wait": 3}<|im_end|>'),

    # 4132: code_execute pandas column not found → show available columns
    _mt(4132, "Show me the revenue column from sales.csv",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read revenue column | OK | T:code_execute S:1/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\\"sales.csv\\")\\nprint(df[\\"revenue\\"].head(20))"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: KeyError: \'revenue\'. Available columns: [\'date\', \'product\', \'Revenue_USD\', \'quantity\', \'region\']<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:column name is Revenue_USD not revenue | XX:code_execute(KeyError) | T:code_execute S:2/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\\"sales.csv\\")\\nprint(df[\\"Revenue_USD\\"].head(20))\\nprint(f\\"\\\\nTotal Revenue: ${df[\'Revenue_USD\'].sum():,.2f}\\")"}<|im_end|>'),

    # 4133: shell SSH connection refused → check service
    _mt(4133, "SSH into my Raspberry Pi at 192.168.1.100",
        "<|im_start|>assistant\n"
        "THOUGHT: G:SSH to Pi | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "ssh pi@192.168.1.100"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ssh: connect to host 192.168.1.100 port 22: Connection refused<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:SSH connection refused | XX:shell(connection refused) | check if host is up | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-NetConnection -ComputerName 192.168.1.100 -Port 22 -InformationLevel Detailed"}<|im_end|>'),

    # 4134: web_search blocked by rate limiting → try different approach
    _mt(4134, "Find the latest Rust version",
        "<|im_start|>assistant\n"
        "THOUGHT: G:latest Rust version | OK | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "latest Rust programming language version", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Search temporarily unavailable. Rate limit exceeded.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:rate limited, try direct fetch | XX:web_search(rate limit) | T:web_fetch S:2/2\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://www.rust-lang.org/"}<|im_end|>'),

    # 4135: shell python module path issue → fix PYTHONPATH
    _mt(4135, "Run the test suite",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run tests | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && pytest tests/ -x -q"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ModuleNotFoundError: No module named 'sovereign_titan'\n\nHint: Make sure the package is installed in development mode or PYTHONPATH is set.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:package not on PYTHONPATH | XX:shell(ModuleNotFoundError) | install in dev mode | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && pip install -e . && pytest tests/ -x -q"}<|im_end|>'),

    # 4136: audio playback fails → check audio service
    _mt(4136, "Play some white noise to help me focus",
        "<|im_start|>assistant\n"
        "THOUGHT: G:play white noise | OK | T:audio_control S:1/2\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "play", "source": "white_noise"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Windows Audio service (Audiosrv) is not running.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:audio service stopped | XX:audio_control(service down) | restart service | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Start-Service Audiosrv; Start-Service AudioEndpointBuilder; echo \'Audio services restarted\'"}<|im_end|>'),

    # 4137: shell git rebase conflict → abort and inform
    _mt(4137, "Rebase my branch onto main",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git rebase onto main | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git rebase main"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Auto-merging src/app.py\nCONFLICT (content): Merge conflict in src/app.py\nerror: could not apply abc1234... Add feature X\nhint: Resolve all conflicts manually, then run \"git rebase --continue\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:rebase conflict | XX:shell(merge conflict) | show conflict details\n"
        "ANSWER: The rebase hit a conflict in `src/app.py`. You have two options:\n1. **Resolve manually**: Edit `src/app.py`, find the `<<<<<<<` markers, choose the correct code, then run `git rebase --continue`\n2. **Abort**: Run `git rebase --abort` to go back to where you were\n\nWould you like me to show the conflicting sections so you can decide?<|im_end|>"),

    # 4138: network_monitor capture permission denied → suggest alternative
    _mt(4138, "Capture network packets for 30 seconds",
        "<|im_start|>assistant\n"
        "THOUGHT: G:capture packets | OK | T:network_monitor S:1/2\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "capture", "duration": 30}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Access denied. Packet capture requires administrator privileges and Npcap/WinPcap.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no capture permissions | XX:network_monitor(access denied) | use netstat instead | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Established | Select-Object LocalAddress, LocalPort, RemoteAddress, RemotePort, @{N=\'Process\';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}} | Sort-Object Process | Format-Table -AutoSize"}<|im_end|>'),

    # 4139: multi-failure: disk check, then SMART, then inform
    _mt(4139, "Check if my hard drive is failing",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check drive health | OK | T:shell S:1/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "wmic diskdrive get status, model, size"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: WMIC is deprecated. Use Get-CimInstance instead.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:WMIC deprecated, use CIM | XX:shell(deprecated command) | T:shell S:2/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PhysicalDisk | Select-Object FriendlyName, MediaType, HealthStatus, OperationalStatus, @{N=\'SizeGB\';E={[math]::Round($_.Size/1GB,1)}}"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: FriendlyName      MediaType  HealthStatus  OperationalStatus  SizeGB\nSamsung 990 Pro   SSD        Healthy       OK                 931.5<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:drive is healthy | H:Samsung 990 Pro, Healthy status\n"
        "ANSWER: Your Samsung 990 Pro SSD (931.5 GB) is reporting **Healthy** status with no operational issues. SSDs don't fail the same way as spinning drives — they wear out gradually. The \"Healthy\" status means the drive's wear indicators are within normal parameters. No immediate action needed.<|im_end|>"),
]
