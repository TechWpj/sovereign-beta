"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 05).

Nums 3080-3099 (20 examples).
Focus: security tools, advanced shell, creative coding, multi-step workflows.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 3080: port_scanner — scan a remote host
    _tc(3080, "Scan ports 80, 443, 8080, and 3389 on 192.168.1.1",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- port states are live network data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: port_scanner with specific ports on 192.168.1.1. (Risk: Low, Time: Seconds)\n"
        "Option B: shell Test-NetConnection for each port. (Risk: Low, Time: Slower, 4 calls)\n"
        "Selection: Option A --- port_scanner handles multiple ports in one call.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns open/closed status for ports 80, 443, 8080, and 3389 on the gateway.\n\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "192.168.1.1", "ports": "80,443,8080,3389"}'),

    # 3081: shell — list large files system-wide
    _tc(3081, "Find all files larger than 1GB on my C drive",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file sizes are runtime filesystem data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-ChildItem recursive with size filter. (Risk: Low, Time: Slow, full scan)\n"
        "Option B: system_map storage query. (Risk: Low, less granular)\n"
        "Selection: Option A --- Get-ChildItem with size filter gives exact file paths and sizes.\n\n"
        "[INTEGRITY CHECK]\n"
        "Scanning entire C: drive may take time. Limited to top 20 results for speed.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of up to 20 files >1GB with paths and sizes.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\ -Recurse -File -ErrorAction SilentlyContinue | Where-Object {$_.Length -gt 1GB} | Sort-Object Length -Descending | Select-Object FullName, @{N=\'GB\';E={[math]::Round($_.Length/1GB,2)}} -First 20"}'),

    # 3082: code_execute — CSV statistics
    _tc(3082, "Generate 100 random exam scores and show the mean, median, and standard deviation",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- random generation and statistics are core Python stdlib\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with random + statistics modules. (Risk: Zero, Time: Instant)\n"
        "Option B: calculator. (Risk: High, cannot generate random data)\n"
        "Selection: Option A --- code_execute handles random generation and stats natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints mean, median, std dev, min, and max of 100 random scores.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import random, statistics\\nscores = [random.randint(40, 100) for _ in range(100)]\\nprint(f\\\"Mean: {statistics.mean(scores):.1f}\\\")\\nprint(f\\\"Median: {statistics.median(scores):.1f}\\\")\\nprint(f\\\"Std Dev: {statistics.stdev(scores):.1f}\\\")\\nprint(f\\\"Min: {min(scores)}, Max: {max(scores)}\\\")"}'),

    # 3083: system_control — launch Steam
    _tc(3083, "Open Steam",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Steam is a known application, launch is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch steam. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process steam. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Steam application window opens.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "steam"}'),

    # 3084: multi-step — search then write notes
    _mt(3084, "Research the OWASP Top 10 and save a summary to a file",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- I know OWASP categories but need to verify the current list\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current OWASP Top 10, then file_write summary. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, list may have changed)\n"
        "Selection: Option A --- search verifies the current list before saving.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: web_search returns the OWASP Top 10 2024 categories.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "OWASP Top 10 2024 vulnerabilities list", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1. A01 Broken Access Control 2. A02 Cryptographic Failures 3. A03 Injection 4. A04 Insecure Design 5. A05 Security Misconfiguration 6. A06 Vulnerable Components 7. A07 Auth Failures 8. A08 Data Integrity Failures 9. A09 Logging Failures 10. A10 SSRF<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- all 10 categories confirmed from search results\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write a formatted markdown summary. (Risk: Low, Time: Instant)\n"
        "Option B: document_create a Word doc. (Risk: Low, but markdown is simpler)\n"
        "Selection: Option A --- markdown file is lightweight and universally readable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: owasp_top10_summary.md created with all 10 categories and descriptions.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "owasp_top10_summary.md", "content": "# OWASP Top 10 (2024)\\n\\n1. **A01 Broken Access Control** — Unauthorized access to resources\\n2. **A02 Cryptographic Failures** — Weak encryption or data exposure\\n3. **A03 Injection** — SQL, NoSQL, OS command injection\\n4. **A04 Insecure Design** — Missing security controls by design\\n5. **A05 Security Misconfiguration** — Default configs, open cloud storage\\n6. **A06 Vulnerable Components** — Outdated libraries with known CVEs\\n7. **A07 Authentication Failures** — Broken auth, weak passwords\\n8. **A08 Data Integrity Failures** — Unsigned updates, insecure deserialization\\n9. **A09 Logging Failures** — Missing audit trails\\n10. **A10 SSRF** — Server-side request forgery\\n"}<|im_end|>'),

    # 3085: encrypted_traffic — analyze traffic to a host
    _tc(3085, "Analyze the encrypted traffic to suspicious-domain.com",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- TLS traffic analysis requires live network inspection\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: encrypted_traffic analyze suspicious-domain.com. (Risk: Low, Time: Seconds)\n"
        "Option B: shell with openssl or curl. (Risk: Low, less comprehensive)\n"
        "Selection: Option A --- encrypted_traffic provides structured TLS analysis.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns TLS version, cipher suite, certificate info, and any anomalies.\n\n"
        "ACTION: encrypted_traffic\n"
        'ACTION_INPUT: {"target": "suspicious-domain.com", "action": "analyze"}'),

    # 3086: shell — git log
    _tc(3086, "Show me the last 10 git commits in my sovereign project",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- git history is runtime repository data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell git log --oneline -10. (Risk: Low, Time: Fast)\n"
        "Option B: shell git log with full format. (Risk: Low, more verbose)\n"
        "Selection: Option A --- oneline format gives concise commit overview.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 10 most recent commit hashes and messages.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git log --oneline -10"}'),

    # 3087: calculator — BMI calculation
    _tc(3087, "Calculate BMI for someone who is 5'10\" and 175 lbs",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- BMI formula is a stable mathematical identity\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with kg/(m^2). (Risk: Zero, Time: Instant)\n"
        "Option B: code_execute with conversion steps. (Risk: Zero, Time: Slightly slower)\n"
        "Selection: Option A --- calculator handles the arithmetic directly. 5'10\" = 1.778m, 175lbs = 79.4kg.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator returns approximately 25.1 (borderline overweight).\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "79.4 / (1.778 ** 2)"}'),

    # 3088: multi-step — check connections then scan suspicious one
    _mt(3088, "Check my network connections and scan any suspicious external IPs",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network connections are live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: network_monitor to list connections, then dns_intel on suspicious IPs. (Risk: Low, Time: Fast)\n"
        "Option B: shell netstat then manual analysis. (Risk: Low, less structured)\n"
        "Selection: Option A --- network_monitor gives structured connection data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of active connections with process names and remote IPs.\n\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "connections"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Active connections:\n- chrome.exe -> 142.250.80.46:443 (Google)\n- python.exe -> 127.0.0.1:8000 (localhost)\n- svchost.exe -> 185.45.67.12:4444 (Unknown)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- 185.45.67.12:4444 via svchost is suspicious, need intel\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: dns_intel full check on 185.45.67.12. (Risk: Low, Time: Fast)\n"
        "Option B: port_scanner on the IP. (Risk: Low, less focused)\n"
        "Selection: Option A --- dns_intel gives ownership, geolocation, and threat intel.\n\n"
        "[INTEGRITY CHECK]\n"
        "Port 4444 is commonly associated with Metasploit. This is a red flag.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: dns_intel returns geolocation, ASN, and any threat indicators for 185.45.67.12.\n\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"target": "185.45.67.12", "check_type": "full"}<|im_end|>'),

    # 3089: file_read — read a Python source file
    _tc(3089, "Show me the contents of settings.py",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- I may know the general structure but need actual file contents\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read with full path. (Risk: Low, Time: Fast)\n"
        "Option B: shell type or Get-Content. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- file_read is the dedicated file reading tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns full contents of settings.py.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\sovereign_titan\\\\settings.py"}'),

    # 3090: system_control — shutdown the PC
    _tc(3090, "Shut down my computer",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- shutdown action is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control shutdown. (Risk: Low, Time: Immediate)\n"
        "Option B: shell shutdown /s. (Risk: Low, Time: Immediate)\n"
        "Selection: Option A --- system_control is the dedicated system power tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: System initiates shutdown sequence.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "shutdown", "target": "system"}'),

    # 3091: browser_interact — click a button
    _tc(3091, "Click the 'Accept Cookies' button on the current page",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- cookie banners vary by site but selector pattern is common\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact click with text-matching selector. (Risk: Low, Time: Instant)\n"
        "Option B: screen_interact click by coordinates. (Risk: Medium, position varies)\n"
        "Selection: Option A --- CSS selector with text match is more reliable across layouts.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Cookie accept button clicked, banner dismissed.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "button:has-text(\'Accept\')"}'),

    # 3092: code_execute — binary conversion
    _tc(3092, "Convert the number 255 to binary, octal, and hexadecimal",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- base conversion is elementary CS\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with bin/oct/hex builtins. (Risk: Zero, Time: Instant)\n"
        "Option B: calculator. (Risk: High, no base conversion support)\n"
        "Selection: Option A --- Python builtins handle base conversion natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints 0b11111111, 0o377, 0xff.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "n = 255\\nprint(f\\\"Binary: {bin(n)}\\\")\\nprint(f\\\"Octal: {oct(n)}\\\")\\nprint(f\\\"Hex: {hex(n)}\\\")"}'),

    # 3093: shell — check DNS resolution
    _tc(3093, "Resolve the IP address for openai.com",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- DNS records change frequently\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Resolve-DnsName. (Risk: Low, Time: Fast)\n"
        "Option B: dns_intel lookup. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Resolve-DnsName gives clean IP output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns A record IP address(es) for openai.com.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Resolve-DnsName openai.com -Type A | Select-Object Name, IPAddress"}'),

    # 3094: software_control — list installed software
    _tc(3094, "Show me all software installed through winget",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed software is runtime system data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: software_control list. (Risk: Low, Time: Seconds)\n"
        "Option B: shell winget list. (Risk: Low, Time: Seconds)\n"
        "Selection: Option A --- software_control wraps winget with structured output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of all winget-managed packages with names and versions.\n\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "list"}'),

    # 3095: multi-step — read config, modify, write back
    _mt(3095, "Change the port in my server config from 3000 to 8080",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- I need to read the file to know its exact format\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read to get current config, then file_write with updated port. (Risk: Low, Time: Fast)\n"
        "Option B: shell sed-style replacement. (Risk: Medium, may corrupt JSON)\n"
        "Selection: Option A --- read first to preserve structure, then write updated version.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: file_read returns the current server.config.json contents.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "server.config.json"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"host": "0.0.0.0", "port": 3000, "debug": false, "workers": 4}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- I have the exact JSON, port change is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with port changed to 8080. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute json.loads + modify + json.dumps. (Risk: Low, overkill for one field)\n"
        "Selection: Option A --- direct write with known structure is simplest.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: server.config.json written with port=8080.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "server.config.json", "content": "{\\\"host\\\": \\\"0.0.0.0\\\", \\\"port\\\": 8080, \\\"debug\\\": false, \\\"workers\\\": 4}"}<|im_end|>'),

    # 3096: audio_control — unmute
    _tc(3096, "Unmute the audio",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- audio_control unmute is a well-defined action\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: audio_control unmute. (Risk: Low, Time: Instant)\n"
        "Option B: shell volume COM objects. (Risk: Medium, complex)\n"
        "Selection: Option A --- dedicated audio tool is simplest.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: System audio unmuted.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "unmute"}'),

    # 3097: verify_screen — check app state
    _tc(3097, "Is my download finished in Chrome?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- download status is runtime UI state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: verify_screen check for download completion in Chrome. (Risk: Low, Time: Fast)\n"
        "Option B: screen_capture then manual analysis. (Risk: Medium, two steps)\n"
        "Selection: Option A --- verify_screen combines capture and VLM analysis.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns whether Chrome download bar shows completed or in-progress status.\n\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "Is there a completed download notification in Chrome? Look for a download bar at the bottom showing a completed file."}'),

    # 3098: user_credentials — get a stored password
    _tc(3098, "What's my Netflix login?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- user credentials are stored locally, not in training data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: user_credentials get netflix all fields. (Risk: Low, Time: Instant)\n"
        "Option B: file_read a credentials file. (Risk: Medium, path unknown)\n"
        "Selection: Option A --- user_credentials is the dedicated credential store.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns stored Netflix username and password.\n\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "get", "site": "netflix", "field": "all"}'),

    # 3099: shell — create a directory structure
    _tc(3099, "Create a new project folder called 'ml-pipeline' with src, tests, and data subdirectories",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- New-Item directory creation is standard PowerShell\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell New-Item to create all directories. (Risk: Low, Time: Instant)\n"
        "Option B: file_write with mkdir. (Risk: Low, but shell is more direct)\n"
        "Selection: Option A --- PowerShell creates multiple directories in one command.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Four directories created: ml-pipeline/src, /tests, /data, /models.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -ItemType Directory -Force -Path ml-pipeline/src, ml-pipeline/tests, ml-pipeline/data, ml-pipeline/models | Select-Object FullName"}'),
]
