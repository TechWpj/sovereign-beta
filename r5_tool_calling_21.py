"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 21).

Nums 3400-3419 (20 examples).
Focus: developer productivity, network diagnostics, data conversion, batch operations.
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

    # 3400: shell — check network adapter speed
    _tc(3400, "What's the link speed of my network adapter?",
        "THOUGHT: G:network adapter speed | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetAdapter | Where-Object Status -eq \'Up\' | Select-Object Name, InterfaceDescription, LinkSpeed, MacAddress | Format-Table -AutoSize"}'),

    # 3401: code_execute — format JSON prettily
    _tc(3401, "Pretty-print this JSON: {\"users\":[{\"name\":\"Alice\",\"age\":30},{\"name\":\"Bob\",\"age\":25}]}",
        "THOUGHT: G:pretty print JSON | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\ndata = json.loads(\'{\\\"users\\\":[{\\\"name\\\":\\\"Alice\\\",\\\"age\\\":30},{\\\"name\\\":\\\"Bob\\\",\\\"age\\\":25}]}\')\\nprint(json.dumps(data, indent=2))"}'),

    # 3402: shell — check SSL certificate expiry
    _tc(3402, "When does the SSL certificate for github.com expire?",
        "THOUGHT: G:check SSL cert expiry | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"import ssl, socket; ctx = ssl.create_default_context(); conn = ctx.wrap_socket(socket.socket(), server_hostname=\'github.com\'); conn.connect((\'github.com\', 443)); cert = conn.getpeercert(); print(f\'Issuer: {dict(x[0] for x in cert[\\\\\"issuer\\\\\"])[\\\\\"organizationName\\\\\"]}\'); print(f\'Expires: {cert[\\\\\"notAfter\\\\\"]}\'); conn.close()\\"" }'),

    # 3403: ANSWER — explain Git rebase vs merge
    _tc(3403, "Should I use git rebase or git merge?",
        "THOUGHT: G:rebase vs merge advice | conceptual, no tool needed\n"
        "ANSWER: Both integrate changes, but with different trade-offs:\n\n"
        "**git merge** (safe default):\n"
        "- Creates a merge commit preserving full history\n"
        "- Non-destructive — no existing commits are changed\n"
        "- History shows when branches diverged and converged\n"
        "- Use for: merging feature branches into main, shared branches\n\n"
        "**git rebase** (clean history):\n"
        "- Replays your commits on top of the target branch\n"
        "- Creates a linear history (no merge commits)\n"
        "- **Rewrites commit hashes** — never rebase shared/pushed commits\n"
        "- Use for: updating a local feature branch before merging, cleaning commit history\n\n"
        "**My recommendation**: Use **rebase** to update your feature branch (`git pull --rebase origin main`), then **merge** (or squash-merge) the feature branch into main. This gives clean history without the risks of rebasing shared branches."),

    # 3404: web_fetch — check a REST API health endpoint
    _tc(3404, "Is our API server healthy?",
        "THOUGHT: G:API health check | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "http://localhost:8000/health"}'),

    # 3405: calculator — unit conversion
    _tc(3405, "Convert 5 miles to kilometers",
        "THOUGHT: G:miles to km | 1 mile = 1.60934 km | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "5 * 1.60934"}'),

    # 3406: multi-step — diagnose network issue
    _mt(3406, "My internet seems slow, can you diagnose it?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:diagnose slow internet | N:speed test, DNS, latency | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "echo \'=== DNS Resolution ==\'; Measure-Command { Resolve-DnsName google.com } | Select-Object @{N=\'DNS_ms\';E={$_.TotalMilliseconds}}; echo \'=== Ping Latency ==\'; ping 8.8.8.8 -n 5 | Select-String \'Average\'; echo \'=== Active Connections ==\'; (Get-NetTCPConnection -State Established).Count"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: === DNS Resolution ==\nDNS_ms: 245.3\n=== Ping Latency ==\n    Average = 85ms\n=== Active Connections ==\n47<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:DNS is slow (245ms), ping is high (85ms) | H:likely network congestion or poor WiFi signal\n"
        "ANSWER: **Network Diagnosis:**\n\n| Test | Result | Assessment |\n|------|--------|------------|\n| DNS Resolution | 245ms | **Slow** (should be <50ms) |\n| Ping Latency | 85ms | **Elevated** (should be <30ms on broadband) |\n| Active Connections | 47 | Normal |\n\n**Likely causes:**\n1. **Slow DNS** — try switching to a faster DNS (1.1.1.1 or 8.8.8.8)\n2. **High latency** — suggests WiFi interference or ISP congestion\n3. Try connecting via **Ethernet cable** to rule out WiFi issues\n\nWant me to change your DNS settings to Cloudflare (1.1.1.1)?<|im_end|>"),

    # 3407: code_execute — generate QR code
    _tc(3407, "Generate a QR code for https://github.com/TechWpj/sovereign",
        "THOUGHT: G:generate QR code | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import qrcode\\nqr = qrcode.make(\'https://github.com/TechWpj/sovereign\')\\nqr.save(\'sovereign_qr.png\')\\nprint(f\'QR code saved as sovereign_qr.png ({qr.size}x{qr.size} pixels)\')"}'),

    # 3408: shell — compare two files
    _tc(3408, "What's different between config.py and config.py.bak?",
        "THOUGHT: G:diff two files | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && Compare-Object (Get-Content config.py) (Get-Content config.py.bak) | Select-Object InputObject, SideIndicator | Format-Table -AutoSize"}'),

    # 3409: system_control — open calculator
    _tc(3409, "Open the calculator app",
        "THOUGHT: G:launch calculator | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Calculator"}'),

    # 3410: code_execute — hex to RGB conversion
    _tc(3410, "Convert #FF6B35 to RGB values",
        "THOUGHT: G:hex to RGB conversion | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "hex_color = \'FF6B35\'\\nr = int(hex_color[0:2], 16)\\ng = int(hex_color[2:4], 16)\\nb = int(hex_color[4:6], 16)\\nprint(f\'#FF6B35 = RGB({r}, {g}, {b})\')\\nprint(f\'Normalized: ({r/255:.3f}, {g/255:.3f}, {b/255:.3f})\')"}'),

    # 3411: shell — check who is logged in
    _tc(3411, "Who else is logged into this computer?",
        "THOUGHT: G:check logged-in users | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "query user 2>$null; if (-not $?) { Get-CimInstance Win32_LogonSession -Filter \\\"LogonType=2 or LogonType=10\\\" | ForEach-Object { $user = (Get-CimAssociatedInstance $_ -ResultClassName Win32_Account -ErrorAction SilentlyContinue).Name; if ($user) { echo $user } } | Select-Object -Unique }"}'),

    # 3412: file_write — create a Python script
    _tc(3412, "Create a simple HTTP server script",
        "THOUGHT: G:write HTTP server script | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\server.py", "content": "\"\"\"Simple HTTP server with CORS support.\"\"\"\\nimport http.server\\nimport json\\n\\nclass Handler(http.server.SimpleHTTPRequestHandler):\\n    def do_GET(self):\\n        if self.path == \'/health\':\\n            self.send_response(200)\\n            self.send_header(\'Content-Type\', \'application/json\')\\n            self.end_headers()\\n            self.wfile.write(json.dumps({\'status\': \'ok\'}).encode())\\n        else:\\n            super().do_GET()\\n\\nif __name__ == \'__main__\':\\n    server = http.server.HTTPServer((\'127.0.0.1\', 8080), Handler)\\n    print(\'Server running on http://127.0.0.1:8080\')\\n    server.serve_forever()\\n"}'),

    # 3413: multi-step — find processes by memory usage
    _mt(3413, "What's using the most memory on my system?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:top memory consumers | N:process list sorted by memory | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 10 ProcessName, Id, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,1)}}, @{N=\'CPU_Min\';E={[math]::Round($_.CPU/60,1)}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ProcessName  Id    MemMB   CPU_Min\n-----------  --    -----   -------\nchrome       4521  2150.3  45.2\npython       9102  1850.0  12.1\nCode         7233  850.0   8.3\nmsedge       3012  720.5   5.1\nsteam        6789  450.2   2.4<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Chrome 2.1GB, Python 1.85GB, VS Code 850MB | H:top 3 using 4.85GB total\n"
        "ANSWER: **Top memory consumers:**\n\n| Process | Memory | Notes |\n|---------|--------|-------|\n| Chrome | 2.15 GB | Consider closing unused tabs |\n| Python | 1.85 GB | May be the Titan server |\n| VS Code | 850 MB | Normal for large projects |\n| Edge | 720 MB | Multiple processes |\n| Steam | 450 MB | Background client |\n\n**Total top 5**: ~6 GB. Chrome and Python are the biggest consumers. Want me to check what the Python process is running?<|im_end|>"),

    # 3414: dns_intel — check nameservers
    _tc(3414, "What nameservers does example.com use?",
        "THOUGHT: G:nameserver records | OK | T:dns_intel\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "example.com", "record_type": "NS"}'),

    # 3415: code_execute — flatten nested list
    _tc(3415, "Flatten this nested list: [[1, [2, 3]], [4, [5, [6]]], 7]",
        "THOUGHT: G:flatten deeply nested list | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def flatten(lst):\\n    result = []\\n    for item in lst:\\n        if isinstance(item, list):\\n            result.extend(flatten(item))\\n        else:\\n            result.append(item)\\n    return result\\n\\nnested = [[1, [2, 3]], [4, [5, [6]]], 7]\\nprint(f\'Input:  {nested}\')\\nprint(f\'Output: {flatten(nested)}\')"}'),

    # 3416: shell — disk partition information
    _tc(3416, "Show me my disk partitions",
        "THOUGHT: G:disk partition info | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Partition | Select-Object DiskNumber, PartitionNumber, DriveLetter, @{N=\'SizeGB\';E={[math]::Round($_.Size/1GB,1)}}, Type | Format-Table -AutoSize"}'),

    # 3417: ANSWER — explain what a reverse proxy is
    _tc(3417, "What is a reverse proxy?",
        "THOUGHT: G:explain reverse proxy | conceptual, no tool needed\n"
        "ANSWER: A **reverse proxy** sits in front of your web servers and forwards client requests to the appropriate backend.\n\n"
        "**Forward proxy** (client-side): Client → Proxy → Internet (hides client identity)\n"
        "**Reverse proxy** (server-side): Internet → Proxy → Backend servers (hides server identity)\n\n"
        "**What it does:**\n"
        "- **Load balancing**: Distributes requests across multiple backend servers\n"
        "- **SSL termination**: Handles HTTPS encryption, backends communicate over plain HTTP\n"
        "- **Caching**: Serves static content without hitting the backend\n"
        "- **Compression**: Gzip responses to reduce bandwidth\n"
        "- **Security**: Hides backend server details, blocks malicious requests, rate limiting\n"
        "- **URL routing**: `/api/*` → API server, `/*` → frontend server\n\n"
        "**Popular reverse proxies:**\n"
        "- **Nginx**: Most popular, config-file based, excellent performance\n"
        "- **Caddy**: Automatic HTTPS, simple config, modern\n"
        "- **Traefik**: Docker-native, auto-discovers services, built-in Let's Encrypt\n"
        "- **HAProxy**: Maximum performance, TCP/HTTP load balancing"),

    # 3418: shell — test network connectivity
    _tc(3418, "Can I reach Google's DNS server?",
        "THOUGHT: G:test connectivity to 8.8.8.8 | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-NetConnection 8.8.8.8 -Port 53 | Select-Object ComputerName, RemotePort, TcpTestSucceeded, @{N=\'Latency_ms\';E={$_.PingReplyDetails.RoundtripTime}}"}'),

    # 3419: code_execute — binary to decimal conversion
    _tc(3419, "Convert binary 11010110 to decimal and hex",
        "THOUGHT: G:binary conversion | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "binary = \'11010110\'\\ndecimal = int(binary, 2)\\nhex_val = hex(decimal)\\noctal = oct(decimal)\\nprint(f\'Binary:  {binary}\')\\nprint(f\'Decimal: {decimal}\')\\nprint(f\'Hex:     {hex_val}\')\\nprint(f\'Octal:   {octal}\')"}'),
]
