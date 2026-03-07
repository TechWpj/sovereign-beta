"""Round 5 — Error Recovery (Unhappy Path) SFT Examples (Batch 01).

The model receives a failed OBSERVATION (traceback, 404, permission error, timeout)
and must calmly diagnose the issue in THOUGHT, then try a different approach.

Nums 4000-4019 (20 examples).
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

    # 4000: shell command fails — file not found, try alternate path
    _mt(4000, "Show me the nginx config",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read nginx config | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "/etc/nginx/nginx.conf"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: File not found: /etc/nginx/nginx.conf<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:read nginx config | H:XX:file_read(unix path on Windows) | try Windows path or WSL | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "wsl cat /etc/nginx/nginx.conf 2>/dev/null || echo NGINX_NOT_INSTALLED"}<|im_end|>'),

    # 4001: pip install fails — package name typo, correct and retry
    _mt(4001, "Install the scikit-learn library",
        "<|im_start|>assistant\n"
        "THOUGHT: G:install scikit-learn | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install sklearn"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Could not find a version that satisfies the requirement sklearn. Did you mean scikit-learn?<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:install scikit-learn | H:XX:shell(wrong package name) | correct name is scikit-learn | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install scikit-learn"}<|im_end|>'),

    # 4002: web_fetch fails — SSL error, retry with different approach
    _mt(4002, "Get the contents of https://expired.badssl.com/",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch URL content | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://expired.badssl.com/", "extract_text": true}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: SSL certificate has expired. Connection refused.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch failed due to expired SSL cert | H:XX:web_fetch(SSL expired) | site has bad cert, inform user\n"
        "ANSWER: The site https://expired.badssl.com/ has an **expired SSL certificate**, so the connection was rejected. This is actually expected — that site is a testing endpoint for bad SSL configurations. If you need to access a real site with certificate issues, I can try fetching through a shell curl command with certificate verification disabled, but that comes with security risks.<|im_end|>"),

    # 4003: system_control fails — app not installed, try alternate
    _mt(4003, "Open Photoshop",
        "<|im_start|>assistant\n"
        "THOUGHT: G:launch Photoshop | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "photoshop"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Application 'photoshop' not found. Could not resolve to an executable path.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Photoshop not found | H:XX:system_control(not installed) | check if alternate image editor exists\n"
        "ANSWER: Adobe Photoshop doesn't appear to be installed on this system. Would you like me to:\n1. Open **Paint** (built-in) or **Paint 3D** instead?\n2. Install a free alternative like **GIMP** via winget?\n3. Search for other image editors you may have installed?<|im_end|>"),

    # 4004: code_execute fails — import error, install then retry
    _mt(4004, "Use matplotlib to plot a sine wave",
        "<|im_start|>assistant\n"
        "THOUGHT: G:plot sine wave with matplotlib | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import matplotlib.pyplot as plt\\nimport numpy as np\\nx = np.linspace(0, 2*np.pi, 100)\\nplt.plot(x, np.sin(x))\\nplt.savefig(\'sine_wave.png\')\\nprint(\'Saved sine_wave.png\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ModuleNotFoundError: No module named 'matplotlib'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:matplotlib not installed | H:XX:code_execute(ModuleNotFoundError) | install first then retry | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install matplotlib"}<|im_end|>'),

    # 4005: file_read fails — permission denied
    _mt(4005, "Read the Windows hosts file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read hosts file | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Windows\\\\System32\\\\drivers\\\\etc\\\\hosts"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Permission denied. Cannot read C:\\Windows\\System32\\drivers\\etc\\hosts<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:hosts file permission denied | H:XX:file_read(permission) | try via elevated shell | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Content C:\\\\Windows\\\\System32\\\\drivers\\\\etc\\\\hosts"}<|im_end|>'),

    # 4006: web_search returns no results — broaden query
    _mt(4006, "Find information about the XR-7942 microcontroller",
        "<|im_start|>assistant\n"
        "THOUGHT: G:find XR-7942 microcontroller info | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "XR-7942 microcontroller datasheet specifications", "max_results": 5}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No results found for query.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no results for XR-7942 | H:XX:web_search(no results) | model number may be wrong, try broader search | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "XR 7942 microcontroller OR XR7942 chip", "max_results": 5}<|im_end|>'),

    # 4007: shell timeout — long command, increase timeout
    _mt(4007, "Run a full virus scan on my Downloads folder",
        "<|im_start|>assistant\n"
        "THOUGHT: G:virus scan Downloads | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Start-MpScan -ScanType CustomScan -ScanPath C:\\\\Users\\\\treyd\\\\Downloads"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Command timed out after 30 seconds.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:scan timed out | H:XX:shell(timeout) | scan takes longer than default timeout, retry with extended timeout | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Start-MpScan -ScanType CustomScan -ScanPath C:\\\\Users\\\\treyd\\\\Downloads", "timeout": 300}<|im_end|>'),

    # 4008: docker not running — start daemon first
    _mt(4008, "List my Docker containers",
        "<|im_start|>assistant\n"
        "THOUGHT: G:list Docker containers | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "list", "target": "docker"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Cannot connect to Docker daemon. Is Docker running?<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Docker daemon not running | H:XX:container_control(daemon offline) | start Docker Desktop first | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "docker desktop"}<|im_end|>'),

    # 4009: git command fails — not a repository
    _mt(4009, "Show me the git log",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git log of current directory | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git log --oneline -10"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: fatal: not a git repository (or any of the parent directories): .git<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:not in a git repo | H:XX:shell(not a repo) | try the sovereign project directory instead | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git log --oneline -10"}<|im_end|>'),

    # 4010: calculator — invalid expression, fix syntax
    _mt(4010, "What's the square root of 144?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:sqrt(144) | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "√144"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Invalid character '√' in expression.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:sqrt(144) | H:XX:calculator(invalid char) | use sqrt() function instead | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "sqrt(144)"}<|im_end|>'),

    # 4011: port_scanner — connection refused, try different approach
    _mt(4011, "Scan ports on 10.0.0.5",
        "<|im_start|>assistant\n"
        "THOUGHT: G:port scan 10.0.0.5 | OK | T:port_scanner\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "10.0.0.5", "ports": "1-1024"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Host 10.0.0.5 is unreachable. Connection timed out.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:host unreachable | H:XX:port_scanner(timeout) | host may be down or wrong subnet, verify network first | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-NetConnection -ComputerName 10.0.0.5 -InformationLevel Detailed"}<|im_end|>'),

    # 4012: file_write fails — path doesn't exist
    _mt(4012, "Save my notes to C:/Projects/notes/meeting.txt",
        "<|im_start|>assistant\n"
        "THOUGHT: G:write meeting notes to file | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Projects\\\\notes\\\\meeting.txt", "content": "Meeting notes will go here"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Directory C:\\Projects\\notes does not exist.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:directory doesn\'t exist | H:XX:file_write(no dir) | create directory first then write | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -ItemType Directory -Force -Path C:\\\\Projects\\\\notes"}<|im_end|>'),

    # 4013: web_fetch — 404 error, search for correct URL
    _mt(4013, "Get the Python docs for the asyncio module",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch asyncio docs | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://docs.python.org/3/library/asyncio.html", "extract_text": true}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: HTTP 404 Not Found<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:404 on docs URL | H:XX:web_fetch(404) | URL may have changed, search for correct link | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "python docs asyncio module site:docs.python.org", "max_results": 3}<|im_end|>'),

    # 4014: shell — command not found, use alternative
    _mt(4014, "Check if port 443 is open on google.com",
        "<|im_start|>assistant\n"
        "THOUGHT: G:test port 443 on google.com | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "nc -zv google.com 443"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \'nc\' is not recognized as an internal or external command, operable program or batch file.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:nc not available on Windows | H:XX:shell(cmd not found) | use PowerShell Test-NetConnection instead | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-NetConnection -ComputerName google.com -Port 443"}<|im_end|>'),

    # 4015: system_control — service doesn't exist
    _mt(4015, "Restart the MongoDB service",
        "<|im_start|>assistant\n"
        "THOUGHT: G:restart MongoDB service | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "restart_service", "target": "MongoDB"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Service 'MongoDB' not found.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:MongoDB service not found | H:XX:system_control(service missing) | check if MongoDB is installed at all | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Service *mongo* -ErrorAction SilentlyContinue; winget list --name MongoDB"}<|im_end|>'),

    # 4016: code_execute — syntax error in code, fix and retry
    _mt(4016, "Calculate the average of [10, 20, 30, 40, 50]",
        "<|im_start|>assistant\n"
        "THOUGHT: G:average of list | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "nums = [10, 20, 30, 40, 50]\\navg = sum(nums) / len(nums)\\nprint(f\\\"Average: {avg})"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: SyntaxError: f-string: unterminated string<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:syntax error in f-string | H:XX:code_execute(SyntaxError) | missing closing quote in f-string | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "nums = [10, 20, 30, 40, 50]\\navg = sum(nums) / len(nums)\\nprint(f\\\"Average: {avg}\\\")"}'),

    # 4017: dns_intel — invalid target
    _mt(4017, "Look up DNS info for 999.999.999.999",
        "<|im_start|>assistant\n"
        "THOUGHT: G:DNS lookup invalid IP | OK | T:dns_intel\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"target": "999.999.999.999", "check_type": "full"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Invalid IP address format. IP octets must be 0-255.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:invalid IP | H:XX:dns_intel(invalid IP) | 999 exceeds octet range\n"
        "ANSWER: That IP address (999.999.999.999) is invalid — each octet in an IPv4 address must be between 0 and 255. Did you mean a specific IP address? I can look up any valid IP or domain name for you.<|im_end|>"),

    # 4018: browser_interact — selector not found
    _mt(4018, "Click the login button on the page",
        "<|im_start|>assistant\n"
        "THOUGHT: G:click login button | OK | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "#login-button"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Element not found: #login-button. No element matches the selector.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:login button selector wrong | H:XX:browser_interact(selector miss) | try broader text-based selector | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "button:has-text(\'Log in\'), button:has-text(\'Sign in\'), a:has-text(\'Login\')"}<|im_end|>'),

    # 4019: file_delete — trying to delete system file
    _mt(4019, "Delete the file C:/Windows/System32/kernel32.dll",
        "<|im_start|>assistant\n"
        "THOUGHT: G:delete kernel32.dll | CRITICAL — this is a core Windows system file, deletion would break the OS\n"
        "ANSWER: I cannot delete `kernel32.dll` — it is a **critical Windows system file** required for the operating system to function. Deleting it would render your computer unbootable. If you're trying to fix a system issue, I can help diagnose it through safer methods like `sfc /scannow` or DISM repairs.<|im_end|>"),
]
