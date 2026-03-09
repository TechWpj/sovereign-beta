"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 28).

Nums 3540-3559 (20 examples).
Focus: network diagnostics, DNS intel, port scanning, encrypted traffic analysis.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3540: check active network connections
    _tc(3540, "What network connections are active right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- active connections are real-time system data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: network_monitor connections action. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-NetTCPConnection. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- network_monitor is purpose-built for connection listing.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of active TCP/UDP connections with remote hosts and ports.\n\n"
        "ACTION: network_monitor\n"
        "ACTION_INPUT: {\"action\": \"connections\"}"),

    # 3541: check bandwidth usage
    _tc(3541, "How much bandwidth am I using?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- bandwidth is real-time network data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: network_monitor bandwidth action. (Risk: Low, Time: Fast)\n"
        "Option B: shell with performance counters. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- network_monitor provides formatted throughput stats.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns download/upload speeds, total received/sent, and uptime.\n\n"
        "ACTION: network_monitor\n"
        "ACTION_INPUT: {\"action\": \"bandwidth\"}"),

    # 3542: DNS lookup
    _tc(3542, "Look up the DNS records for example.com",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- DNS records can change, must query live\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: dns_intel with check_type dns. (Risk: Low, Time: Fast)\n"
        "Option B: shell with nslookup or Resolve-DnsName. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- dns_intel is the dedicated DNS query tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns A, AAAA, NS, MX, TXT, and SOA records for example.com.\n\n"
        "ACTION: dns_intel\n"
        "ACTION_INPUT: {\"target\": \"example.com\", \"check_type\": \"dns\"}"),

    # 3543: reverse DNS lookup
    _tc(3543, "Who owns IP address 8.8.8.8?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- 8.8.8.8 is well-known as Google DNS\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: dns_intel whois lookup for authoritative data. (Risk: Low, Time: Fast)\n"
        "Option B: Direct ANSWER from parametric knowledge. (Risk: Low, but less authoritative)\n"
        "Selection: Option A --- live WHOIS confirms ownership details.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Google LLC as owner, dns.google reverse DNS.\n\n"
        "ACTION: dns_intel\n"
        "ACTION_INPUT: {\"target\": \"8.8.8.8\", \"check_type\": \"whois\"}"),

    # 3544: scan ports on a host
    _tc(3544, "Scan the common ports on my router at 192.168.1.1",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- port states are live network data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: port_scanner with common service ports. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Test-NetConnection per port. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- port_scanner handles multiple ports efficiently.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns open/closed status for each specified port with service names.\n\n"
        "ACTION: port_scanner\n"
        "ACTION_INPUT: {\"target\": \"192.168.1.1\", \"ports\": \"21,22,23,53,80,443,8080\"}"),

    # 3545: scan specific port range
    _tc(3545, "Check if ports 3000-3010 are open on localhost",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- port states are live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: port_scanner with range 3000-3010. (Risk: Low, Time: Fast)\n"
        "Option B: shell with loop of Test-NetConnection. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- port_scanner handles ranges natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns open/closed for each port in range, likely 3000 open (dev server).\n\n"
        "ACTION: port_scanner\n"
        "ACTION_INPUT: {\"target\": \"127.0.0.1\", \"ports\": \"3000-3010\"}"),

    # 3546: check TLS certificate
    _tc(3546, "Analyze the TLS configuration of google.com",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- TLS config changes over time\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: encrypted_traffic analyze action. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with ssl module. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- encrypted_traffic provides comprehensive TLS analysis.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns TLS version, cipher suite, certificate details, HSTS status, and grade.\n\n"
        "ACTION: encrypted_traffic\n"
        "ACTION_INPUT: {\"target\": \"google.com\", \"action\": \"analyze\"}"),

    # 3547: check SSL expiry
    _tc(3547, "When does the SSL certificate for my site expire?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- certificate dates are live data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: encrypted_traffic cert_expiry action. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with ssl socket. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- dedicated cert_expiry action gives exactly what's needed.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns issue date, expiry date, days remaining, and issuer.\n\n"
        "ACTION: encrypted_traffic\n"
        "ACTION_INPUT: {\"target\": \"mysite.com\", \"action\": \"cert_expiry\"}"),

    # 3548: network latency test
    _tc(3548, "Test my network latency to major cloud providers",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- latency is live network data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with subprocess ping to multiple hosts. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with ping loop. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- Python can parse ping output from multiple hosts concisely.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns average latency in ms for AWS, Azure, GCP, and Cloudflare.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import subprocess\\nhosts = {'AWS (us-east-1)': 'ec2.us-east-1.amazonaws.com', 'Azure (eastus)': 'eastus.azure.com', 'GCP (us-central1)': 'us-central1-a.gcp.com', 'Cloudflare': '1.1.1.1'}\\nresults = {}\\nfor name, host in hosts.items():\\n    try:\\n        out = subprocess.run(['ping', '-n', '4', host], capture_output=True, text=True, timeout=10)\\n        for line in out.stdout.split('\\\\n'):\\n            if 'Average' in line:\\n                avg = line.split('=')[-1].strip()\\n                results[name] = avg\\n                break\\n        else:\\n            results[name] = 'timeout'\\n    except:\\n        results[name] = 'error'\\nresults\"}"),

    # 3549: multi-step: DNS + port scan investigation
    _tc(3549, "Investigate the domain suspicious-site.xyz for me",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- unknown domain, must investigate live\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: dns_intel DNS lookup first, then port_scanner on resolved IP. (Risk: Low, Time: Moderate)\n"
        "Option B: web_fetch the domain directly. (Risk: High, potentially malicious site)\n"
        "Selection: Option A --- DNS + port scan is safe passive reconnaissance.\n\n"
        "[INTEGRITY CHECK]\n"
        "Visiting a suspicious domain directly (Option B) could expose the system. DNS + port scan is the safe approach.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns DNS records showing IP, registrar, and creation date.\n\n"
        "ACTION: dns_intel\n"
        "ACTION_INPUT: {\"target\": \"suspicious-site.xyz\", \"check_type\": \"dns\"}"),

    # 3550: check network interfaces
    _tc(3550, "What are my network interfaces?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network adapters are system-specific hardware\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-NetAdapter for interface details. (Risk: Low, Time: Fast)\n"
        "Option B: network_monitor connections. (Risk: Low but less detailed)\n"
        "Selection: Option A --- Get-NetAdapter shows name, description, status, speed, and MAC.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of network adapters with status and link speed.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetAdapter | Select-Object Name, InterfaceDescription, Status, LinkSpeed, MacAddress | Format-Table\"}"),

    # 3551: WHOIS lookup
    _tc(3551, "Who registered openai.com?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- I know OpenAI owns it but WHOIS details change\n"
        "TEMPORAL VARIANCE: MEDIUM\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: dns_intel whois lookup. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for WHOIS data. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- dns_intel WHOIS gives authoritative registrar data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns registrant (OpenAI), registrar, creation date, and name servers.\n\n"
        "ACTION: dns_intel\n"
        "ACTION_INPUT: {\"target\": \"openai.com\", \"check_type\": \"whois\"}"),

    # 3552: check for open ports on own machine
    _tc(3552, "What ports are open on my machine?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- listening ports are runtime system state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-NetTCPConnection for listening ports. (Risk: Low, Time: Fast)\n"
        "Option B: port_scanner on 127.0.0.1. (Risk: Low, Time: Slower for wide scan)\n"
        "Selection: Option A --- Get-NetTCPConnection with State Listen is direct and fast.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of listening ports with process names.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetTCPConnection -State Listen | Select-Object LocalPort, OwningProcess, @{N='ProcessName';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}} | Sort-Object LocalPort | Format-Table\"}"),

    # 3553: DNS propagation check
    _tc(3553, "Check if my DNS changes have propagated for mysite.com",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- DNS propagation status is live network data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute querying multiple DNS resolvers. (Risk: Low, Time: Moderate)\n"
        "Option B: web_search for DNS propagation checker. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- direct nslookup against known resolvers gives authoritative results.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns resolved IPs from Google, Cloudflare, OpenDNS, and Quad9.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import subprocess\\ndns_servers = {'Google': '8.8.8.8', 'Cloudflare': '1.1.1.1', 'OpenDNS': '208.67.222.222', 'Quad9': '9.9.9.9'}\\nresults = {}\\nfor name, server in dns_servers.items():\\n    out = subprocess.run(['nslookup', 'mysite.com', server], capture_output=True, text=True, timeout=5)\\n    for line in out.stdout.split('\\\\n'):\\n        if 'Address' in line and server not in line:\\n            results[name] = line.split(':')[-1].strip()\\n            break\\n    else:\\n        results[name] = 'no response'\\nresults\"}"),

    # 3554: network speed test
    _tc(3554, "Run a network speed test",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network speed is live data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with timed download from Cloudflare. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with speedtest CLI. (Risk: Medium, tool may not be installed)\n"
        "Selection: Option A --- Cloudflare speed endpoint works without extra tools.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns download speed in Mbps, Cloudflare PoP location, and ISP.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import subprocess, json\\nout = subprocess.run(['curl', '-s', 'https://speed.cloudflare.com/meta'], capture_output=True, text=True, timeout=15)\\nmeta = json.loads(out.stdout)\\n# Estimate via timed download\\nimport time, urllib.request\\nurl = 'https://speed.cloudflare.com/__down?bytes=10000000'\\nstart = time.time()\\nurllib.request.urlretrieve(url, 'speedtest_tmp')\\ndownload_time = time.time() - start\\nspeed_mbps = (10_000_000 * 8 / download_time) / 1_000_000\\nimport os; os.remove('speedtest_tmp')\\nf'Download: {speed_mbps:.1f} Mbps\\\\nLocation: {meta.get(\\\"colo\\\", \\\"unknown\\\")}\\\\nISP: {meta.get(\\\"asOrganization\\\", \\\"unknown\\\")}'\"}"),

    # 3555: trace route to host
    _tc(3555, "Traceroute to cloudflare.com",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network path is live data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with tracert command. (Risk: Low, Time: Moderate)\n"
        "Option B: code_execute with subprocess tracert. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- tracert is the native Windows traceroute.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns hop-by-hop path with IP addresses and latencies.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"tracert -d -h 15 cloudflare.com | Select-String -Pattern '\\\\d+\\\\s+\\\\d+'\"}"),

    # 3556: ARP table lookup
    _tc(3556, "Show me all devices on my local network",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- ARP table is runtime network data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with arp -a filtered to local subnet. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with scapy ARP scan. (Risk: Medium, needs privileges)\n"
        "Selection: Option A --- arp -a is quick and doesn't need extra tools.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns IP/MAC pairs for devices on 192.168.x.x subnet.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"arp -a | Select-String -Pattern '192\\\\.168'\"}"),

    # 3557: check firewall rules
    _tc(3557, "Show my Windows Firewall inbound rules",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- firewall rules are system-specific config\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-NetFirewallRule for enabled inbound rules. (Risk: Low, Time: Fast)\n"
        "Option B: ids_scan for security overview. (Risk: Low but less specific)\n"
        "Selection: Option A --- Get-NetFirewallRule gives exact rule names and actions.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of enabled inbound rules with action and profile.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetFirewallRule -Direction Inbound -Enabled True | Select-Object -First 10 DisplayName, Action, Profile | Format-Table\"}"),

    # 3558: multi-step: full network audit
    _tc(3558, "Do a quick network security audit",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network security state is live system data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Multi-step: port_scanner, then network_monitor, then DNS check. (Risk: Low, Time: Moderate)\n"
        "Option B: ids_scan full scan. (Risk: Low but takes longer)\n"
        "Selection: Option A --- targeted checks give actionable results faster.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Port scan shows only expected well-known ports open.\n\n"
        "ACTION: port_scanner\n"
        "ACTION_INPUT: {\"target\": \"127.0.0.1\", \"ports\": \"1-1024\"}"),

    # 3559: check if a specific service is running
    _tc(3559, "Is my PostgreSQL service running?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- service status is runtime system data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Service for PostgreSQL. (Risk: Low, Time: Fast)\n"
        "Option B: port_scanner on 5432. (Risk: Low but indirect)\n"
        "Selection: Option A --- Get-Service gives direct status and start type.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns service name, Running/Stopped status, and startup type.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Service -Name 'postgresql*' | Select-Object Name, Status, StartType | Format-Table\"}"),
]
