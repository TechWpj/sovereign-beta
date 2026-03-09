"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 21).

Nums 3400-3419 (20 examples).
Focus: developer productivity, network diagnostics, data conversion, batch operations.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3400: shell --- check network adapter speed
    _tc(3400, "What's the link speed of my network adapter?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network adapter speed is runtime hardware data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-NetAdapter filtering by status. (Risk: Low, Time: Fast)\n"
        "Option B: shell with ipconfig. (Risk: Low, but does not show link speed)\n"
        "Selection: Option A --- Get-NetAdapter provides link speed directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns adapter name, description, and link speed for active adapters.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetAdapter | Where-Object Status -eq \'Up\' | Select-Object Name, InterfaceDescription, LinkSpeed, MacAddress | Format-Table -AutoSize"}'),

    # 3401: code_execute --- format JSON prettily
    _tc(3401, "Pretty-print this JSON: {\"users\":[{\"name\":\"Alice\",\"age\":30},{\"name\":\"Bob\",\"age\":25}]}",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- JSON formatting is deterministic stdlib operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with json.dumps indent=2. (Risk: Low, Time: Fast)\n"
        "Option B: shell with python -m json.tool. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- code_execute gives clean output with proper formatting.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns indented JSON with users array containing Alice and Bob.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\ndata = json.loads(\'{\\\"users\\\":[{\\\"name\\\":\\\"Alice\\\",\\\"age\\\":30},{\\\"name\\\":\\\"Bob\\\",\\\"age\\\":25}]}\')\\nprint(json.dumps(data, indent=2))"}'),

    # 3402: shell --- check SSL certificate expiry
    _tc(3402, "When does the SSL certificate for github.com expire?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- certificate expiry is live network data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Python ssl module to inspect cert. (Risk: Low, Time: Fast)\n"
        "Option B: shell with openssl s_client. (Risk: Low, but openssl may not be installed)\n"
        "Selection: Option A --- Python ssl is available everywhere.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns issuer organization and notAfter date for github.com.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"import ssl, socket; ctx = ssl.create_default_context(); conn = ctx.wrap_socket(socket.socket(), server_hostname=\'github.com\'); conn.connect((\'github.com\', 443)); cert = conn.getpeercert(); print(f\'Issuer: {dict(x[0] for x in cert[\\\\\"issuer\\\\\"])[\\\\\"organizationName\\\\\"]}\'); print(f\'Expires: {cert[\\\\\"notAfter\\\\\"]}\'); conn.close()\\"" }'),

    # 3403: ANSWER --- explain Git rebase vs merge
    _tc(3403, "Should I use git rebase or git merge?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- Git rebase vs merge is well-established knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Direct answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for current Git best practices. (Risk: Low, but unnecessary)\n"
        "Selection: Option A --- this is stable, foundational version control knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: Both integrate changes, but with different trade-offs:\n\n"
        "**git merge** (safe default):\n"
        "- Creates a merge commit preserving full history\n"
        "- Non-destructive --- no existing commits are changed\n"
        "- History shows when branches diverged and converged\n"
        "- Use for: merging feature branches into main, shared branches\n\n"
        "**git rebase** (clean history):\n"
        "- Replays your commits on top of the target branch\n"
        "- Creates a linear history (no merge commits)\n"
        "- **Rewrites commit hashes** --- never rebase shared/pushed commits\n"
        "- Use for: updating a local feature branch before merging, cleaning commit history\n\n"
        "**My recommendation**: Use **rebase** to update your feature branch (`git pull --rebase origin main`), then **merge** (or squash-merge) the feature branch into main. This gives clean history without the risks of rebasing shared branches."),

    # 3404: web_fetch --- check a REST API health endpoint
    _tc(3404, "Is our API server healthy?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- API health is real-time server status\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the localhost health endpoint. (Risk: Low, Time: Fast)\n"
        "Option B: shell with curl or Invoke-WebRequest. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- web_fetch is the dedicated URL fetcher.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns JSON with health status from localhost:8000/health.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "http://localhost:8000/health"}'),

    # 3405: calculator --- unit conversion
    _tc(3405, "Convert 5 miles to kilometers",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- unit conversion factor 1 mile = 1.60934 km is constant\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with 5 * 1.60934. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute with formatted output. (Risk: Low, Time: Overkill)\n"
        "Selection: Option A --- single multiplication is ideal for calculator.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: 5 miles = 8.0467 km.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "5 * 1.60934"}'),

    # 3406: multi-step --- diagnose network issue
    _tc(3406, "My internet seems slow, can you diagnose it?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network performance is real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with combined DNS, ping, and connection count. (Risk: Low, Time: Moderate)\n"
        "Option B: network_monitor tool. (Risk: Low, Time: Less detail)\n"
        "Selection: Option A --- combined diagnostics in one command gives comprehensive picture.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns DNS resolution time, ping latency to 8.8.8.8, and active connection count.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "echo \'=== DNS Resolution ==\'; Measure-Command { Resolve-DnsName google.com } | Select-Object @{N=\'DNS_ms\';E={$_.TotalMilliseconds}}; echo \'=== Ping Latency ==\'; ping 8.8.8.8 -n 5 | Select-String \'Average\'; echo \'=== Active Connections ==\'; (Get-NetTCPConnection -State Established).Count"}'),

    # 3407: code_execute --- generate QR code
    _tc(3407, "Generate a QR code for https://github.com/TechWpj/sovereign",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- qrcode library API is stable\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with qrcode library. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for online QR generator. (Risk: Low, but sends URL externally)\n"
        "Selection: Option A --- local generation keeps data private.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: QR code PNG saved to disk with size info printed.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import qrcode\\nqr = qrcode.make(\'https://github.com/TechWpj/sovereign\')\\nqr.save(\'sovereign_qr.png\')\\nprint(f\'QR code saved as sovereign_qr.png ({qr.size}x{qr.size} pixels)\')"}'),

    # 3408: shell --- compare two files
    _tc(3408, "What's different between config.py and config.py.bak?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime filesystem data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Compare-Object. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with difflib. (Risk: Low, Time: Slightly slower)\n"
        "Selection: Option A --- Compare-Object is PowerShell's built-in diff tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns lines that differ with side indicators (=> or <=).\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && Compare-Object (Get-Content config.py) (Get-Content config.py.bak) | Select-Object InputObject, SideIndicator | Format-Table -AutoSize"}'),

    # 3409: system_control --- open calculator
    _tc(3409, "Open the calculator app",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Calculator is a standard Windows app\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Calculator. (Risk: Low, Time: Instant)\n"
        "Option B: shell with Start-Process calc.exe. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- system_control is the canonical launcher.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator app launches successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Calculator"}'),

    # 3410: code_execute --- hex to RGB conversion
    _tc(3410, "Convert #FF6B35 to RGB values",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- hex to RGB conversion is deterministic math\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with int(hex, 16) parsing. (Risk: Low, Time: Fast)\n"
        "Option B: calculator with manual hex conversion. (Risk: Medium, error-prone)\n"
        "Selection: Option A --- Python handles hex parsing cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: RGB(255, 107, 53) and normalized float values.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "hex_color = \'FF6B35\'\\nr = int(hex_color[0:2], 16)\\ng = int(hex_color[2:4], 16)\\nb = int(hex_color[4:6], 16)\\nprint(f\'#FF6B35 = RGB({r}, {g}, {b})\')\\nprint(f\'Normalized: ({r/255:.3f}, {g/255:.3f}, {b/255:.3f})\')"}'),

    # 3411: shell --- check who is logged in
    _tc(3411, "Who else is logged into this computer?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- logged-in users are real-time session data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with query user command. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-CimInstance Win32_LogonSession. (Risk: Low, Time: More detailed)\n"
        "Selection: Option A --- query user is the simplest check, with CIM fallback.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of logged-in usernames with session type.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "query user 2>$null; if (-not $?) { Get-CimInstance Win32_LogonSession -Filter \\\"LogonType=2 or LogonType=10\\\" | ForEach-Object { $user = (Get-CimAssociatedInstance $_ -ResultClassName Win32_Account -ErrorAction SilentlyContinue).Name; if ($user) { echo $user } } | Select-Object -Unique }"}'),

    # 3412: file_write --- create a Python script
    _tc(3412, "Create a simple HTTP server script",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- http.server module API is stable\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with http.server-based script. (Risk: Low, Time: Fast)\n"
        "Option B: file_write with Flask app. (Risk: Low, but adds dependency)\n"
        "Selection: Option A --- stdlib-only solution with zero dependencies.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: server.py created with GET handler and health endpoint.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\server.py", "content": "\"\"\"Simple HTTP server with CORS support.\"\"\"\\nimport http.server\\nimport json\\n\\nclass Handler(http.server.SimpleHTTPRequestHandler):\\n    def do_GET(self):\\n        if self.path == \'/health\':\\n            self.send_response(200)\\n            self.send_header(\'Content-Type\', \'application/json\')\\n            self.end_headers()\\n            self.wfile.write(json.dumps({\'status\': \'ok\'}).encode())\\n        else:\\n            super().do_GET()\\n\\nif __name__ == \'__main__\':\\n    server = http.server.HTTPServer((\'127.0.0.1\', 8080), Handler)\\n    print(\'Server running on http://127.0.0.1:8080\')\\n    server.serve_forever()\\n"}'),

    # 3413: multi-step --- find processes by memory usage
    _tc(3413, "What's using the most memory on my system?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- process memory usage is real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Process sorted by WorkingSet64. (Risk: Low, Time: Fast)\n"
        "Option B: system_map with process query. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Get-Process gives precise memory and CPU columns.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 10 processes by memory with MB and CPU minutes.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 10 ProcessName, Id, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,1)}}, @{N=\'CPU_Min\';E={[math]::Round($_.CPU/60,1)}} | Format-Table -AutoSize"}'),

    # 3414: dns_intel --- check nameservers
    _tc(3414, "What nameservers does example.com use?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- DNS records are live data that can change\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: dns_intel with NS record type. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Resolve-DnsName. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- dns_intel is the purpose-built DNS tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns NS records listing authoritative nameservers for example.com.\n\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "example.com", "record_type": "NS"}'),

    # 3415: code_execute --- flatten nested list
    _tc(3415, "Flatten this nested list: [[1, [2, 3]], [4, [5, [6]]], 7]",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- recursive list flattening is deterministic algorithm\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with recursive flatten function. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with itertools.chain. (Risk: Low, but only one level deep)\n"
        "Selection: Option A --- recursive approach handles arbitrary nesting depth.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Output is [1, 2, 3, 4, 5, 6, 7].\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def flatten(lst):\\n    result = []\\n    for item in lst:\\n        if isinstance(item, list):\\n            result.extend(flatten(item))\\n        else:\\n            result.append(item)\\n    return result\\n\\nnested = [[1, [2, 3]], [4, [5, [6]]], 7]\\nprint(f\'Input:  {nested}\')\\nprint(f\'Output: {flatten(nested)}\')"}'),

    # 3416: shell --- disk partition information
    _tc(3416, "Show me my disk partitions",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk partitions are hardware-specific runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Partition. (Risk: Low, Time: Fast)\n"
        "Option B: shell with diskpart list volume. (Risk: Low, but requires elevation)\n"
        "Selection: Option A --- Get-Partition works without admin privileges.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns disk number, partition number, drive letter, size, and type.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Partition | Select-Object DiskNumber, PartitionNumber, DriveLetter, @{N=\'SizeGB\';E={[math]::Round($_.Size/1GB,1)}}, Type | Format-Table -AutoSize"}'),

    # 3417: ANSWER --- explain what a reverse proxy is
    _tc(3417, "What is a reverse proxy?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- reverse proxy is well-established networking concept\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Direct answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for current reverse proxy documentation. (Risk: Low, unnecessary)\n"
        "Selection: Option A --- this is stable foundational infrastructure knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: A **reverse proxy** sits in front of your web servers and forwards client requests to the appropriate backend.\n\n"
        "**Forward proxy** (client-side): Client -> Proxy -> Internet (hides client identity)\n"
        "**Reverse proxy** (server-side): Internet -> Proxy -> Backend servers (hides server identity)\n\n"
        "**What it does:**\n"
        "- **Load balancing**: Distributes requests across multiple backend servers\n"
        "- **SSL termination**: Handles HTTPS encryption, backends communicate over plain HTTP\n"
        "- **Caching**: Serves static content without hitting the backend\n"
        "- **Compression**: Gzip responses to reduce bandwidth\n"
        "- **Security**: Hides backend server details, blocks malicious requests, rate limiting\n"
        "- **URL routing**: `/api/*` -> API server, `/*` -> frontend server\n\n"
        "**Popular reverse proxies:**\n"
        "- **Nginx**: Most popular, config-file based, excellent performance\n"
        "- **Caddy**: Automatic HTTPS, simple config, modern\n"
        "- **Traefik**: Docker-native, auto-discovers services, built-in Let's Encrypt\n"
        "- **HAProxy**: Maximum performance, TCP/HTTP load balancing"),

    # 3418: shell --- test network connectivity
    _tc(3418, "Can I reach Google's DNS server?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network connectivity is real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Test-NetConnection to 8.8.8.8 port 53. (Risk: Low, Time: Fast)\n"
        "Option B: shell with ping 8.8.8.8. (Risk: Low, but less detail)\n"
        "Selection: Option A --- Test-NetConnection shows TCP success and latency.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: TcpTestSucceeded=True with latency in single-digit milliseconds.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-NetConnection 8.8.8.8 -Port 53 | Select-Object ComputerName, RemotePort, TcpTestSucceeded, @{N=\'Latency_ms\';E={$_.PingReplyDetails.RoundtripTime}}"}'),

    # 3419: code_execute --- binary to decimal conversion
    _tc(3419, "Convert binary 11010110 to decimal and hex",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- binary conversion is deterministic math\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with int(binary, 2) and hex/oct. (Risk: Low, Time: Fast)\n"
        "Option B: calculator with manual binary computation. (Risk: Medium, error-prone)\n"
        "Selection: Option A --- Python handles base conversion natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: 11010110 = 214 decimal = 0xd6 hex.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "binary = \'11010110\'\\ndecimal = int(binary, 2)\\nhex_val = hex(decimal)\\noctal = oct(decimal)\\nprint(f\'Binary:  {binary}\')\\nprint(f\'Decimal: {decimal}\')\\nprint(f\'Hex:     {hex_val}\')\\nprint(f\'Octal:   {octal}\')"}'),
]
