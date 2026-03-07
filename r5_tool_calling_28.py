"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 28).

Nums 3540-3559 (20 examples).
Focus: network diagnostics, DNS intel, port scanning, encrypted traffic analysis.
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

    # 3540: check active network connections
    _tc(3540, "What network connections are active right now?",
        "THOUGHT: G:show active network connections | H:none | N:connection list | T:network_monitor\n"
        "ACTION: network_monitor\n"
        "ACTION_INPUT: {\"action\": \"connections\"}\n"
        "OBSERVATION: Active connections:\n  TCP  192.168.1.100:54321 -> 140.82.112.4:443   (github.com) ESTABLISHED\n  TCP  192.168.1.100:54400 -> 162.159.135.234:443 (discord.com) ESTABLISHED\n  TCP  192.168.1.100:54555 -> 52.96.166.130:443   (outlook.office365.com) ESTABLISHED\n  UDP  192.168.1.100:5353  -> *:*                  (mDNS)\n  TCP  127.0.0.1:8000      -> 127.0.0.1:54600      (localhost) ESTABLISHED\n  Total: 5 active connections\n"
        "ANSWER: You have **5 active connections**:\n\n| Remote | Port | Protocol | Status |\n|--------|------|----------|--------|\n| github.com | 443 | TCP | Established |\n| discord.com | 443 | TCP | Established |\n| outlook.office365.com | 443 | TCP | Established |\n| mDNS | 5353 | UDP | Listening |\n| localhost:8000 | local | TCP | Established |"),

    # 3541: check bandwidth usage
    _tc(3541, "How much bandwidth am I using?",
        "THOUGHT: G:check bandwidth usage | H:none | N:throughput stats | T:network_monitor\n"
        "ACTION: network_monitor\n"
        "ACTION_INPUT: {\"action\": \"bandwidth\"}\n"
        "OBSERVATION: Interface: Ethernet\n  Download: 2.4 MB/s\n  Upload: 0.3 MB/s\n  Total received: 4.2 GB\n  Total sent: 1.1 GB\n  Uptime: 6h 32m\n"
        "ANSWER: Current bandwidth usage:\n\n| Metric | Value |\n|--------|-------|\n| Download | 2.4 MB/s |\n| Upload | 0.3 MB/s |\n| Total received | 4.2 GB |\n| Total sent | 1.1 GB |\n| Session uptime | 6h 32m |"),

    # 3542: DNS lookup
    _tc(3542, "Look up the DNS records for example.com",
        "THOUGHT: G:DNS records for example.com | H:domain | N:DNS query | T:dns_intel\n"
        "ACTION: dns_intel\n"
        "ACTION_INPUT: {\"target\": \"example.com\", \"check_type\": \"dns\"}\n"
        "OBSERVATION: DNS Records for example.com:\n  A:     93.184.216.34\n  AAAA:  2606:2800:220:1:248:1893:25c8:1946\n  NS:    a.iana-servers.net, b.iana-servers.net\n  MX:    (none)\n  TXT:   v=spf1 -all\n  SOA:   ns.icann.org hostmaster.icann.org\n"
        "ANSWER: DNS records for **example.com**:\n\n| Type | Value |\n|------|-------|\n| A | 93.184.216.34 |\n| AAAA | 2606:2800:220:1:248:1893:25c8:1946 |\n| NS | a.iana-servers.net, b.iana-servers.net |\n| MX | (none) |\n| TXT | `v=spf1 -all` |\n| SOA | ns.icann.org |"),

    # 3543: reverse DNS lookup
    _tc(3543, "Who owns IP address 8.8.8.8?",
        "THOUGHT: G:identify IP owner | H:IP 8.8.8.8 | N:reverse lookup | T:dns_intel\n"
        "ACTION: dns_intel\n"
        "ACTION_INPUT: {\"target\": \"8.8.8.8\", \"check_type\": \"whois\"}\n"
        "OBSERVATION: WHOIS for 8.8.8.8:\n  Organization: Google LLC\n  Network: 8.8.8.0/24\n  CIDR: 8.8.8.0/24\n  Reverse DNS: dns.google\n  Country: US\n  Registered: 2014-03-14\n"
        "ANSWER: **8.8.8.8** belongs to **Google LLC** — it's their public DNS resolver (`dns.google`). Registered since 2014, US-based."),

    # 3544: scan ports on a host
    _tc(3544, "Scan the common ports on my router at 192.168.1.1",
        "THOUGHT: G:scan router ports | H:IP 192.168.1.1 | N:port scan | T:port_scanner\n"
        "ACTION: port_scanner\n"
        "ACTION_INPUT: {\"target\": \"192.168.1.1\", \"ports\": \"21,22,23,53,80,443,8080\"}\n"
        "OBSERVATION: Port scan results for 192.168.1.1:\n  22/tcp   closed  ssh\n  53/tcp   open    dns\n  80/tcp   open    http\n  443/tcp  open    https\n  21/tcp   closed  ftp\n  23/tcp   closed  telnet\n  8080/tcp closed  http-alt\n  Scan completed in 1.2s\n"
        "ANSWER: Port scan of your router (192.168.1.1):\n\n| Port | Service | Status |\n|------|---------|--------|\n| 53 | DNS | Open |\n| 80 | HTTP | Open |\n| 443 | HTTPS | Open |\n| 21 | FTP | Closed |\n| 22 | SSH | Closed |\n| 23 | Telnet | Closed |\n| 8080 | HTTP-Alt | Closed |\n\nThe router's web admin interface is accessible (80/443). Good that Telnet and FTP are closed."),

    # 3545: scan specific port range
    _tc(3545, "Check if ports 3000-3010 are open on localhost",
        "THOUGHT: G:check local port range | H:localhost | N:port scan range | T:port_scanner\n"
        "ACTION: port_scanner\n"
        "ACTION_INPUT: {\"target\": \"127.0.0.1\", \"ports\": \"3000-3010\"}\n"
        "OBSERVATION: Port scan results for 127.0.0.1:\n  3000/tcp open    (React dev server)\n  3001/tcp closed\n  3002/tcp closed\n  3003/tcp closed\n  3004/tcp closed\n  3005/tcp closed\n  3006/tcp closed\n  3007/tcp closed\n  3008/tcp closed\n  3009/tcp closed\n  3010/tcp closed\n  Scan completed in 0.4s\n"
        "ANSWER: Only **port 3000** is open (likely your React dev server). Ports 3001-3010 are all closed."),

    # 3546: check TLS certificate
    _tc(3546, "Analyze the TLS configuration of google.com",
        "THOUGHT: G:TLS analysis of google.com | H:domain | N:SSL config | T:encrypted_traffic\n"
        "ACTION: encrypted_traffic\n"
        "ACTION_INPUT: {\"target\": \"google.com\", \"action\": \"analyze\"}\n"
        "OBSERVATION: TLS Analysis for google.com:443\n  Protocol: TLS 1.3\n  Cipher: TLS_AES_256_GCM_SHA384\n  Certificate:\n    Subject: *.google.com\n    Issuer: GTS CA 1C3 (Google Trust Services)\n    Valid: 2025-02-10 to 2025-05-05\n    Key: EC P-256\n    SANs: *.google.com, google.com, *.appengine.google.com\n  HSTS: max-age=31536000\n  Grade: A+\n"
        "ANSWER: TLS configuration for **google.com** — Grade: **A+**\n\n| Setting | Value |\n|---------|-------|\n| Protocol | TLS 1.3 |\n| Cipher | AES-256-GCM-SHA384 |\n| Certificate | *.google.com (EC P-256) |\n| Issuer | Google Trust Services |\n| Expires | May 5, 2025 |\n| HSTS | Enabled (1 year) |"),

    # 3547: check SSL expiry
    _tc(3547, "When does the SSL certificate for my site expire?",
        "THOUGHT: G:check SSL cert expiry | H:website | N:cert dates | T:encrypted_traffic\n"
        "ACTION: encrypted_traffic\n"
        "ACTION_INPUT: {\"target\": \"mysite.com\", \"action\": \"cert_expiry\"}\n"
        "OBSERVATION: Certificate expiry for mysite.com:\n  Not Before: 2024-12-01 00:00:00 UTC\n  Not After:  2025-05-31 23:59:59 UTC\n  Days remaining: 85\n  Issuer: Let's Encrypt Authority X3\n  Auto-renew: unknown\n"
        "ANSWER: Your SSL certificate for mysite.com expires **May 31, 2025** — **85 days** remaining. Issued by Let's Encrypt. If you have certbot configured, it should auto-renew at 30 days."),

    # 3548: network latency test
    _tc(3548, "Test my network latency to major cloud providers",
        "THOUGHT: G:latency test to cloud providers | H:none | N:ping multiple hosts | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import subprocess\\nhosts = {'AWS (us-east-1)': 'ec2.us-east-1.amazonaws.com', 'Azure (eastus)': 'eastus.azure.com', 'GCP (us-central1)': 'us-central1-a.gcp.com', 'Cloudflare': '1.1.1.1'}\\nresults = {}\\nfor name, host in hosts.items():\\n    try:\\n        out = subprocess.run(['ping', '-n', '4', host], capture_output=True, text=True, timeout=10)\\n        for line in out.stdout.split('\\\\n'):\\n            if 'Average' in line:\\n                avg = line.split('=')[-1].strip()\\n                results[name] = avg\\n                break\\n        else:\\n            results[name] = 'timeout'\\n    except:\\n        results[name] = 'error'\\nresults\"}\n"
        "OBSERVATION: {'AWS (us-east-1)': '24ms', 'Azure (eastus)': '18ms', 'GCP (us-central1)': '31ms', 'Cloudflare': '8ms'}\n"
        "ANSWER: Network latency to cloud providers:\n\n| Provider | Latency |\n|----------|--------|\n| Cloudflare | 8ms |\n| Azure (East US) | 18ms |\n| AWS (US East) | 24ms |\n| GCP (US Central) | 31ms |\n\nAll connections are healthy. Cloudflare has the lowest latency since they have a nearby edge node."),

    # 3549: multi-step: DNS + port scan investigation
    _mt(3549, "Investigate the domain suspicious-site.xyz for me",
        "<|im_start|>assistant\n"
        "THOUGHT: G:investigate suspicious domain | H:domain name | N:DNS + port scan | T:dns_intel S:1/2\n"
        "ACTION: dns_intel\n"
        "ACTION_INPUT: {\"target\": \"suspicious-site.xyz\", \"check_type\": \"dns\"}\n"
        "OBSERVATION: DNS Records for suspicious-site.xyz:\n  A:     185.234.219.47\n  NS:    ns1.shady-registrar.com, ns2.shady-registrar.com\n  MX:    (none)\n  TXT:   (none)\n  Created: 2025-02-28\n  Registrar: Unknown Registrar LLC\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: DNS shows recently created domain, shady registrar | S:2/2 check open ports\n"
        "ACTION: port_scanner\n"
        "ACTION_INPUT: {\"target\": \"185.234.219.47\", \"ports\": \"21,22,80,443,8080,8443\"}\n"
        "OBSERVATION: Port scan results for 185.234.219.47:\n  80/tcp   open    http\n  443/tcp  open    https\n  22/tcp   open    ssh\n  8080/tcp open    http-alt\n  21/tcp   closed  ftp\n  8443/tcp closed  https-alt\n"
        "ANSWER: Investigation of **suspicious-site.xyz**:\n\n**Red flags:**\n- Domain created **6 days ago** (Feb 28, 2025)\n- Registered through \"Unknown Registrar LLC\"\n- No MX records (can't receive email — unusual for legit sites)\n- No SPF/DKIM records\n- Shady nameservers\n\n**Open ports:** 22 (SSH), 80 (HTTP), 443 (HTTPS), 8080 (alt HTTP)\n\nThis looks suspicious. The domain is brand new, uses a questionable registrar, and has an unusual port configuration. I'd recommend not visiting it.\n"
        "<|im_end|>"),

    # 3550: check network interfaces
    _tc(3550, "What are my network interfaces?",
        "THOUGHT: G:list network interfaces | H:none | N:adapter info | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetAdapter | Select-Object Name, InterfaceDescription, Status, LinkSpeed, MacAddress | Format-Table\"}\n"
        "OBSERVATION: Name     InterfaceDescription             Status LinkSpeed MacAddress\n----     --------------------             ------ --------- ----------\nEthernet Intel(R) I225-V                  Up     2.5 Gbps  A0:B1:C2:D3:E4:F5\nWi-Fi    Intel(R) Wi-Fi 6E AX211 160MHz   Up     2.4 Gbps  F5:E4:D3:C2:B1:A0\nLoopback Loopback Pseudo-Interface 1      Up     1.0 Gbps  \n"
        "ANSWER: Your network interfaces:\n\n| Name | Adapter | Status | Speed |\n|------|---------|--------|-------|\n| Ethernet | Intel I225-V | Up | 2.5 Gbps |\n| Wi-Fi | Intel Wi-Fi 6E AX211 | Up | 2.4 Gbps |\n| Loopback | Loopback | Up | 1.0 Gbps |"),

    # 3551: WHOIS lookup
    _tc(3551, "Who registered openai.com?",
        "THOUGHT: G:WHOIS for openai.com | H:domain | N:registrant info | T:dns_intel\n"
        "ACTION: dns_intel\n"
        "ACTION_INPUT: {\"target\": \"openai.com\", \"check_type\": \"whois\"}\n"
        "OBSERVATION: WHOIS for openai.com:\n  Registrant: OpenAI OpCo, LLC\n  Registrar: MarkMonitor Inc.\n  Created: 2015-04-15\n  Expires: 2026-04-15\n  Name Servers: ns-1091.awsdns-08.org, ns-2005.awsdns-58.co.uk\n  Status: clientDeleteProhibited, clientTransferProhibited\n  Country: US\n"
        "ANSWER: **openai.com** WHOIS info:\n\n| Field | Value |\n|-------|-------|\n| Registrant | OpenAI OpCo, LLC |\n| Registrar | MarkMonitor Inc. |\n| Created | April 15, 2015 |\n| Expires | April 15, 2026 |\n| Status | Delete + Transfer protected |\n| DNS | AWS Route 53 |"),

    # 3552: check for open ports on own machine
    _tc(3552, "What ports are open on my machine?",
        "THOUGHT: G:check own open ports | H:none | N:listening ports | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetTCPConnection -State Listen | Select-Object LocalPort, OwningProcess, @{N='ProcessName';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}} | Sort-Object LocalPort | Format-Table\"}\n"
        "OBSERVATION: LocalPort OwningProcess ProcessName\n--------- ------------- -----------\n      135          1040 svchost\n      445             4 System\n     5040          8236 svchost\n     8000         12456 python\n    27015         23400 steam\n    49664          1040 svchost\n"
        "ANSWER: Open (listening) ports on your machine:\n\n| Port | Process | Purpose |\n|------|---------|--------|\n| 135 | svchost | RPC Endpoint Mapper |\n| 445 | System | SMB File Sharing |\n| 5040 | svchost | Windows service |\n| 8000 | python | Sovereign Titan API |\n| 27015 | steam | Steam client |\n\nPort 8000 is your Titan server. Nothing unexpected."),

    # 3553: DNS propagation check
    _tc(3553, "Check if my DNS changes have propagated for mysite.com",
        "THOUGHT: G:DNS propagation check | H:domain | N:query multiple DNS servers | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import subprocess\\ndns_servers = {'Google': '8.8.8.8', 'Cloudflare': '1.1.1.1', 'OpenDNS': '208.67.222.222', 'Quad9': '9.9.9.9'}\\nresults = {}\\nfor name, server in dns_servers.items():\\n    out = subprocess.run(['nslookup', 'mysite.com', server], capture_output=True, text=True, timeout=5)\\n    for line in out.stdout.split('\\\\n'):\\n        if 'Address' in line and server not in line:\\n            results[name] = line.split(':')[-1].strip()\\n            break\\n    else:\\n        results[name] = 'no response'\\nresults\"}\n"
        "OBSERVATION: {'Google': '203.0.113.50', 'Cloudflare': '203.0.113.50', 'OpenDNS': '198.51.100.25', 'Quad9': '203.0.113.50'}\n"
        "ANSWER: DNS propagation for mysite.com:\n\n| DNS Provider | Resolved IP | Status |\n|-------------|-------------|--------|\n| Google (8.8.8.8) | 203.0.113.50 | Updated |\n| Cloudflare (1.1.1.1) | 203.0.113.50 | Updated |\n| Quad9 (9.9.9.9) | 203.0.113.50 | Updated |\n| OpenDNS (208.67.222.222) | 198.51.100.25 | **Stale** |\n\n3/4 resolvers have your new IP. OpenDNS still has the old one — it should catch up within a few hours."),

    # 3554: network speed test
    _tc(3554, "Run a network speed test",
        "THOUGHT: G:internet speed test | H:none | N:download/upload speed | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import subprocess, json\\nout = subprocess.run(['curl', '-s', 'https://speed.cloudflare.com/meta'], capture_output=True, text=True, timeout=15)\\nmeta = json.loads(out.stdout)\\n# Estimate via timed download\\nimport time, urllib.request\\nurl = 'https://speed.cloudflare.com/__down?bytes=10000000'\\nstart = time.time()\\nurllib.request.urlretrieve(url, 'speedtest_tmp')\\ndownload_time = time.time() - start\\nspeed_mbps = (10_000_000 * 8 / download_time) / 1_000_000\\nimport os; os.remove('speedtest_tmp')\\nf'Download: {speed_mbps:.1f} Mbps\\\\nLocation: {meta.get(\\\"colo\\\", \\\"unknown\\\")}\\\\nISP: {meta.get(\\\"asOrganization\\\", \\\"unknown\\\")}'\"}\n"
        "OBSERVATION: Download: 487.3 Mbps\\nLocation: DFW\\nISP: AT&T Services\n"
        "ANSWER: Speed test results:\n\n| Metric | Value |\n|--------|-------|\n| Download | 487.3 Mbps |\n| Cloudflare PoP | DFW (Dallas) |\n| ISP | AT&T Services |\n\nGood download speed for a residential connection."),

    # 3555: trace route to host
    _tc(3555, "Traceroute to cloudflare.com",
        "THOUGHT: G:traceroute to cloudflare.com | H:none | N:path trace | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"tracert -d -h 15 cloudflare.com | Select-String -Pattern '\\\\d+\\\\s+\\\\d+'\"}\n"
        "OBSERVATION:   1     1 ms     1 ms     1 ms  192.168.1.1\n  2     8 ms     7 ms     8 ms  10.0.0.1\n  3    12 ms    11 ms    12 ms  68.86.103.1\n  4    15 ms    14 ms    15 ms  68.86.91.249\n  5    18 ms    17 ms    18 ms  162.158.50.1\n  6     8 ms     8 ms     8 ms  104.16.132.229\n"
        "ANSWER: Route to cloudflare.com (6 hops):\n\n| Hop | IP | Latency |\n|-----|----|---------|\n| 1 | 192.168.1.1 (router) | 1ms |\n| 2 | 10.0.0.1 (gateway) | 8ms |\n| 3 | 68.86.103.1 (ISP) | 12ms |\n| 4 | 68.86.91.249 (ISP) | 15ms |\n| 5 | 162.158.50.1 (Cloudflare edge) | 18ms |\n| 6 | 104.16.132.229 (Cloudflare) | 8ms |\n\nClean path with no packet loss. Only 6 hops to reach Cloudflare's network."),

    # 3556: ARP table lookup
    _tc(3556, "Show me all devices on my local network",
        "THOUGHT: G:list local network devices | H:none | N:ARP table | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"arp -a | Select-String -Pattern '192\\\\.168'\"}\n"
        "OBSERVATION:   192.168.1.1           a0-b1-c2-d3-e4-f5     dynamic\n  192.168.1.50          00-11-22-33-44-55     dynamic\n  192.168.1.102         aa-bb-cc-dd-ee-ff     dynamic\n  192.168.1.150         12-34-56-78-9a-bc     dynamic\n  192.168.1.255         ff-ff-ff-ff-ff-ff     static\n"
        "ANSWER: Devices on your local network:\n\n| IP | MAC Address | Type |\n|----|-------------|------|\n| 192.168.1.1 | a0:b1:c2:d3:e4:f5 | Router |\n| 192.168.1.50 | 00:11:22:33:44:55 | Device |\n| 192.168.1.102 | aa:bb:cc:dd:ee:ff | Device |\n| 192.168.1.150 | 12:34:56:78:9a:bc | Device |\n\n4 active devices (excluding broadcast). You could use `nmap -sn 192.168.1.0/24` for more detailed discovery."),

    # 3557: check firewall rules
    _tc(3557, "Show my Windows Firewall inbound rules",
        "THOUGHT: G:list firewall inbound rules | H:none | N:firewall config | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetFirewallRule -Direction Inbound -Enabled True | Select-Object -First 10 DisplayName, Action, Profile | Format-Table\"}\n"
        "OBSERVATION: DisplayName                          Action Profile\n-----------                          ------ -------\nCore Networking - DNS (UDP-In)       Allow  Any\nCore Networking - DHCP (UDP-In)      Allow  Any\nSteam                                Allow  Private\nDiscord                              Allow  Private\nPython                               Allow  Private\nFile and Printer Sharing (SMB-In)    Allow  Domain, Private\nRemote Desktop (TCP-In)              Block  Public\nmDNS (UDP-In)                        Allow  Any\nSSDP Discovery (UDP-In)              Allow  Private\nWorld Wide Web Services (HTTP-In)    Allow  Any\n"
        "ANSWER: Top 10 enabled inbound firewall rules:\n\n| Rule | Action | Profile |\n|------|--------|--------|\n| DNS (UDP) | Allow | Any |\n| DHCP (UDP) | Allow | Any |\n| Steam | Allow | Private |\n| Discord | Allow | Private |\n| Python | Allow | Private |\n| SMB File Sharing | Allow | Domain, Private |\n| Remote Desktop | **Block** | Public |\n| mDNS | Allow | Any |\n| SSDP Discovery | Allow | Private |\n| HTTP (WWW) | Allow | Any |\n\nRemote Desktop is properly blocked on public networks."),

    # 3558: multi-step: full network audit
    _mt(3558, "Do a quick network security audit",
        "<|im_start|>assistant\n"
        "THOUGHT: G:network security audit | H:none | N:open ports + connections + DNS | T:port_scanner S:1/3\n"
        "ACTION: port_scanner\n"
        "ACTION_INPUT: {\"target\": \"127.0.0.1\", \"ports\": \"1-1024\"}\n"
        "OBSERVATION: Port scan results for 127.0.0.1:\n  135/tcp  open    msrpc\n  445/tcp  open    microsoft-ds\n  Scan completed in 3.1s\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: only 2 well-known ports open | S:2/3 check active connections\n"
        "ACTION: network_monitor\n"
        "ACTION_INPUT: {\"action\": \"connections\"}\n"
        "OBSERVATION: Active connections:\n  TCP  192.168.1.100:54321 -> 140.82.112.4:443   (github.com) ESTABLISHED\n  TCP  192.168.1.100:54400 -> 162.159.135.234:443 (discord.com) ESTABLISHED\n  TCP  127.0.0.1:8000      -> 127.0.0.1:54600     (localhost) ESTABLISHED\n  Total: 3 active connections\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: all connections look legitimate | S:3/3 check DNS config\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-DnsClientServerAddress -AddressFamily IPv4 | Select-Object InterfaceAlias, ServerAddresses | Format-Table\"}\n"
        "OBSERVATION: InterfaceAlias ServerAddresses\n-------------- ---------------\nEthernet       {1.1.1.1, 1.0.0.1}\nWi-Fi          {192.168.1.1}\n"
        "ANSWER: **Quick Network Security Audit:**\n\n**Open Ports (well-known range):** Only 135 (RPC) and 445 (SMB) — standard Windows services. No unexpected listeners.\n\n**Active Connections:** 3 total, all to known services (GitHub, Discord, localhost). No suspicious outbound connections.\n\n**DNS:** Ethernet uses Cloudflare (1.1.1.1) — good. Wi-Fi uses router DNS (192.168.1.1) — consider switching to Cloudflare there too.\n\n**Verdict:** Your network looks clean. Consider disabling SMB (port 445) if you don't use file sharing.\n"
        "<|im_end|>"),

    # 3559: check if a specific service is running
    _tc(3559, "Is my PostgreSQL service running?",
        "THOUGHT: G:check PostgreSQL service status | H:none | N:service query | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Service -Name 'postgresql*' | Select-Object Name, Status, StartType | Format-Table\"}\n"
        "OBSERVATION: Name                Status StartType\n----                ------ ---------\npostgresql-x64-16   Running Automatic\n"
        "ANSWER: Yes, **PostgreSQL 16** is running (auto-start enabled)."),
]
