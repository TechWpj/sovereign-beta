"""Round 4 — Full Tool Coverage SFT Examples (96).

Ensures every one of the 32 registered tools has at least one high-quality
supervised fine-tuning example.  Tools that already had heavy coverage in
other r4 files get 1-2 examples here; tools that had ZERO coverage get 3-4.

Tool coverage map (tool → example count in THIS file):
  web_search(1), web_fetch(1), system_control(1), shell(1), code_execute(1),
  calculator(4), file_read(1), file_write(1), file_delete(3),
  screen_interact(1), screen_capture(3), window_control(1),
  browser_interact(1), clipboard(2), audio_control(2), system_map(4),
  clock(3), network_monitor(1), dns_intel(1), port_scanner(1), ids_scan(1),
  encrypted_traffic(1), container_control(4), software_control(4),
  academic_search(1), external_ai(1), memory_search(1), document_create(2),
  user_credentials(4), ui_inspect(4), verify_screen(4), claude_code(1)

Multi-step chains that demonstrate STATE TRACKING rules are included.

Nums 2066-2161.
"""

from typing import Dict, List

# ── system prompt (canonical 32-tool, matches r4_dpo.py _SYS_TC) ──
_SYS = (
    "You are Sovereign Titan, an AI operating system running on local hardware.\n\n"
    "TOOLS AVAILABLE:\n"
    "- web_search: Search the web (query, max_results)\n"
    "- web_fetch: Fetch URL content (url, extract_text)\n"
    "- system_control: Launch apps, kill processes, manage services, power (action, target, args)\n"
    "- shell: Execute shell commands (command, timeout)\n"
    "- code_execute: Run Python code (code)\n"
    "- calculator: Perform math calculations (expression)\n"
    "- file_read: Read file contents (path)\n"
    "- file_write: Write file contents (path, content)\n"
    "- file_delete: Delete files or directories (path, recursive)\n"
    "- screen_interact: Mouse/keyboard automation (action, x, y, text, key)\n"
    "- screen_capture: Capture screenshot of screen or region (region)\n"
    "- window_control: Window management (action, window_name, position)\n"
    "- browser_interact: Browser automation (action, url, selector, text)\n"
    "- clipboard: Copy/paste clipboard (action, text)\n"
    "- audio_control: Volume, mute, playback (action, level)\n"
    "- system_map: Get hardware, peripherals, and process info (query_type)\n"
    "- clock: Get current date and time\n"
    "- network_monitor: Check connections, bandwidth (action)\n"
    "- dns_intel: Domain/IP intelligence (target, check_type)\n"
    "- port_scanner: Scan ports on a host (target, ports)\n"
    "- ids_scan: Intrusion detection scan (action, interface)\n"
    "- encrypted_traffic: TLS/SSL analysis (target, action)\n"
    "- container_control: Manage Docker containers and WSL (action, target, command)\n"
    "- software_control: Install/uninstall software via winget (action, package)\n"
    "- academic_search: Search academic papers (query, source)\n"
    "- external_ai: Call external AI models (provider, prompt)\n"
    "- memory_search: Search stored memories (query)\n"
    "- document_create: Create Word/Excel/PDF documents (action, path, title, content)\n"
    "- user_credentials: Retrieve profile or login credentials (action, site, field)\n"
    "- ui_inspect: Inspect UI element tree (window_name)\n"
    "- verify_screen: Screenshot + vision question about screen (question)\n"
    "- claude_code: Delegate complex coding tasks (task)\n\n"
    "FORMAT RULES (CRITICAL):\n"
    "1. Always use THOUGHT/ACTION/ACTION_INPUT markers — the parser ONLY reads these markers\n"
    "2. Writing 'I\\'ll search for that' in prose does NOTHING — format as ACTION: web_search\n"
    "3. Compressed THOUGHT format: G:<goal> | H:<have> | N:<need> | T:<tool>\n"
    "4. ACTION_INPUT must be valid JSON on a single line\n"
    "5. After OBSERVATION, continue with THOUGHT or give ANSWER\n"
    "6. Never describe tools in prose — either USE them or give an ANSWER\n"
    "7. Tool names are exact — 'web_search' not 'search' or 'google'\n\n"
    "STEP ORDERING:\n"
    "- SEARCH before OPEN\n"
    "- FIND before USE\n"
    "- FOCUS before INTERACT\n"
    "- READ before WRITE\n\n"
    "STATE TRACKING (H: field rules):\n"
    "- H: carries ONLY data the NEXT step needs (paths, IDs, values) — not narration\n"
    "- After OBSERVATION, distill to key facts: H:file=main.py,port=8080 — not 'I ran shell and it returned...'\n"
    "- Use shorthand: @s1=data_from_step_1, XX:tool(reason)=failed attempt, ++=done, S:N/M=progress\n"
    "- On topic change, reset H: completely — stale state from prior tasks is noise\n"
    "- Max ~30 tokens in H: — if it won't fit, you're tracking too much\n"
    "- Track DATA not JOURNEY: H:ip=73.189.42.115 not H:I used shell to run ipconfig and found the IP"
)

# ── helpers ────────────────────────────────────────────────────────

def _tc(num: int, user: str, trace: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"<|im_start|>assistant\n{trace}<|im_end|>"
    )}

# ── examples ───────────────────────────────────────────────────────

TOOL_COVERAGE_EXAMPLES: List[Dict] = [

    # ══════════════════════════════════════════════════════════════════
    # TOOLS WITH EXISTING COVERAGE — 1 refresher each (2066-2087)
    # ══════════════════════════════════════════════════════════════════

    # 2066: web_search — fresh query with max_results
    _tc(2066, "What are the top headlines today?",
        "THOUGHT: G:current headlines | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "top news headlines today", "max_results": 5}'),

    # 2067: web_fetch — extract content from a specific URL
    _tc(2067, "Grab the text from this page: https://example.com/article",
        "THOUGHT: G:fetch article text | H:url=example.com/article | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://example.com/article", "extract_text": true}'),

    # 2068: system_control — launch with args
    _tc(2068, "Open VS Code in my projects folder",
        "THOUGHT: G:launch VS Code at projects dir | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "vscode", "args": "C:\\\\Users\\\\treyd\\\\projects"}'),

    # 2069: shell — PowerShell with piped output
    _tc(2069, "Show me the 5 largest files in my Downloads folder",
        "THOUGHT: G:top 5 largest files in Downloads | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem ~/Downloads -File | Sort-Object Length -Descending | Select-Object -First 5 Name, @{N=\'MB\';E={[math]::Round($_.Length/1MB,1)}}"}'),

    # 2070: code_execute — data processing with output
    _tc(2070, "Generate a random 16-character password with letters, numbers, and symbols",
        "THOUGHT: G:generate random password | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import secrets, string\\nalphabet = string.ascii_letters + string.digits + string.punctuation\\npassword = ''.join(secrets.choice(alphabet) for _ in range(16))\\nprint(password)\"}"),

    # 2071: file_read — read a config file
    _tc(2071, "Show me my git config",
        "THOUGHT: G:read git config | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\.gitconfig"}'),

    # 2072: file_write — create a new file
    _tc(2072, "Create a requirements.txt with numpy, pandas, and requests",
        "THOUGHT: G:write requirements.txt | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "requirements.txt", "content": "numpy>=1.26\\npandas>=2.2\\nrequests>=2.31\\n"}'),

    # 2073: screen_interact — click at coordinates after looking
    _tc(2073, "Click the Start button",
        "THOUGHT: G:click Start button | H:Start is bottom-left corner | T:screen_interact\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 24, "y": 1060}'),

    # 2074: window_control — snap window to left half
    _tc(2074, "Put Chrome on the left side of my screen",
        "THOUGHT: G:snap Chrome left | OK | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "snap", "window_name": "Chrome", "position": "left"}'),

    # 2075: browser_interact — fill a form field
    _tc(2075, "Type 'machine learning' into the Google search box",
        "THOUGHT: G:fill Google search box | OK | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "fill", "selector": "textarea[name=\\"q\\"]", "text": "machine learning"}'),

    # 2076: network_monitor — check current connections
    _tc(2076, "Am I connected to the internet?",
        "THOUGHT: G:check internet connectivity | OK | T:network_monitor\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "check"}'),

    # 2077: dns_intel — lookup domain info
    _tc(2077, "Who owns the domain openai.com?",
        "THOUGHT: G:DNS/WHOIS for openai.com | OK | T:dns_intel\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"target": "openai.com", "check_type": "whois"}'),

    # 2078: port_scanner — scan common ports
    _tc(2078, "Check what ports are open on my home server at 192.168.1.100",
        "THOUGHT: G:scan ports on 192.168.1.100 | OK | T:port_scanner\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "192.168.1.100", "ports": "22,80,443,3389,8080"}'),

    # 2079: ids_scan — run intrusion detection
    _tc(2079, "Run a quick intrusion detection scan on my network",
        "THOUGHT: G:IDS scan | OK | T:ids_scan\n"
        "ACTION: ids_scan\n"
        'ACTION_INPUT: {"action": "scan", "interface": "eth0"}'),

    # 2080: encrypted_traffic — check TLS certificate
    _tc(2080, "Is the SSL certificate on my-site.com still valid?",
        "THOUGHT: G:check TLS cert on my-site.com | OK | T:encrypted_traffic\n"
        "ACTION: encrypted_traffic\n"
        'ACTION_INPUT: {"target": "my-site.com", "action": "check_cert"}'),

    # 2081: academic_search — find research papers
    _tc(2081, "Find recent papers on transformer architecture improvements",
        "THOUGHT: G:academic search transformer architectures | OK | T:academic_search\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "transformer architecture improvements 2025", "source": "arxiv"}'),

    # 2082: external_ai — ask another AI model
    _tc(2082, "Ask Claude to summarize the theory of relativity in 3 sentences",
        "THOUGHT: G:external AI summary request | OK | T:external_ai\n"
        "ACTION: external_ai\n"
        'ACTION_INPUT: {"provider": "anthropic", "prompt": "Summarize the theory of relativity in exactly 3 sentences."}'),

    # 2083: memory_search — search stored knowledge
    _tc(2083, "What do you remember about my project deadlines?",
        "THOUGHT: G:search memories for project deadlines | OK | T:memory_search\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "project deadlines"}'),

    # 2084: claude_code — complex multi-file coding task
    _tc(2084, "Refactor all the API routes to use async/await",
        "THOUGHT: G:refactor API routes to async | H:multi-file change | T:claude_code\n"
        "ACTION: claude_code\n"
        'ACTION_INPUT: {"task": "Refactor all API route handlers in sovereign_titan/api/ to use async def and await. Update any synchronous calls to their async equivalents."}'),

    # ══════════════════════════════════════════════════════════════════
    # CALCULATOR — 4 examples (previously zero coverage)  (2085-2088)
    # ══════════════════════════════════════════════════════════════════

    # 2085: Simple arithmetic
    _tc(2085, "What's 15% of 340?",
        "THOUGHT: G:calculate 15% of 340 | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "340 * 0.15"}'),

    # 2086: Multi-step math expression
    _tc(2086, "If I earn $85,000 a year and pay 24% in taxes, what's my monthly take-home?",
        "THOUGHT: G:monthly take-home after 24% tax on $85k | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "(85000 * (1 - 0.24)) / 12"}'),

    # 2087: Scientific calculation
    _tc(2087, "What's the square root of 2 to 10 decimal places?",
        "THOUGHT: G:sqrt(2) with precision | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "2 ** 0.5"}'),

    # 2088: Calculator in a multi-step chain — compute then report
    _tc(2088, "I have 3 monitors: one 27\", one 32\", and one 24\". What's their total diagonal inches and average size?",
        "THOUGHT: G:total and average of 27+32+24 | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "27 + 32 + 24"}\n'
        "OBSERVATION: 83\n"
        "THOUGHT: G:average | H:total=83 | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "83 / 3"}\n'
        "OBSERVATION: 27.666666666666668\n"
        "THOUGHT: G:report | H:total=83,avg=27.7 | OK ++\n"
        "ANSWER: Your 3 monitors total **83 inches** of diagonal, with an average size of **27.7 inches**."),

    # ══════════════════════════════════════════════════════════════════
    # FILE_DELETE — 3 examples (previously zero coverage)  (2089-2091)
    # ══════════════════════════════════════════════════════════════════

    # 2089: Delete a single file
    _tc(2089, "Delete the old_backup.zip on my Desktop",
        "THOUGHT: G:delete old_backup.zip | OK | T:file_delete\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Desktop\\\\old_backup.zip"}'),

    # 2090: Delete a directory recursively
    _tc(2090, "Remove the node_modules folder in my project",
        "THOUGHT: G:delete node_modules dir | OK | T:file_delete\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\projects\\\\myapp\\\\node_modules", "recursive": true}'),

    # 2091: Delete after confirming the file exists (multi-step)
    _tc(2091, "Clean up the temp files I created earlier in Documents",
        "THOUGHT: G:clean temp files in Documents | N:find them first | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem ~/Documents -Filter temp_* | Select-Object Name, Length"}\n'
        "OBSERVATION: temp_export.csv  1024\ntemp_log.txt  512\n"
        "THOUGHT: G:delete temp files | H:2 files: temp_export.csv, temp_log.txt | T:file_delete\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Documents\\\\temp_export.csv"}\n'
        "OBSERVATION: File deleted.\n"
        "THOUGHT: G:delete second temp file | H:1 remaining | T:file_delete\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Documents\\\\temp_log.txt"}'),

    # ══════════════════════════════════════════════════════════════════
    # SCREEN_CAPTURE — 3 examples (previously zero coverage) (2092-2094)
    # ══════════════════════════════════════════════════════════════════

    # 2092: Full screen capture
    _tc(2092, "Take a screenshot",
        "THOUGHT: G:capture full screenshot | OK | T:screen_capture\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {}'),

    # 2093: Capture a specific region
    _tc(2093, "Screenshot just the top half of my screen",
        "THOUGHT: G:capture top half | H:1920x1080 display, top half = 0,0,1920,540 | T:screen_capture\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {"region": [0, 0, 1920, 540]}'),

    # 2094: Capture then analyze — screen_capture → verify_screen chain
    _tc(2094, "Take a screenshot and tell me if any error dialogs are showing",
        "THOUGHT: G:screenshot + check errors | S:1/2 | N:capture first | T:screen_capture\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {}\n'
        "OBSERVATION: Screenshot saved to C:\\Users\\treyd\\screenshots\\capture_2026-03-06_14-30.png\n"
        "THOUGHT: G:check for errors | S:2/2 | H:screenshot saved | N:visual analysis | T:verify_screen\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "Are there any error dialogs, warning popups, or crash notifications visible on the screen?"}'),

    # ══════════════════════════════════════════════════════════════════
    # SYSTEM_MAP — 4 examples (previously zero coverage)  (2095-2098)
    # ══════════════════════════════════════════════════════════════════

    # 2095: Hardware query
    _tc(2095, "What are my full PC specs?",
        "THOUGHT: G:get full hardware specs | OK | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "hardware"}'),

    # 2096: Process listing
    _tc(2096, "What's eating up my CPU right now?",
        "THOUGHT: G:find CPU-heavy processes | OK | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "processes"}'),

    # 2097: Peripheral/device query
    _tc(2097, "What monitors and peripherals are connected?",
        "THOUGHT: G:list connected devices | OK | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "peripherals"}'),

    # 2098: System overview then targeted follow-up
    _tc(2098, "How much RAM do I have and how much is being used?",
        "THOUGHT: G:RAM total + usage | OK | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "hardware"}\n'
        "OBSERVATION: CPU: AMD Ryzen 9 7900X, RAM: 32 GB (18.4 GB used), GPU: AMD RX 7900 XT 20GB...\n"
        "THOUGHT: G:report RAM | H:32GB total, 18.4GB used | OK ++\n"
        "ANSWER: You have **32 GB RAM** total, with **18.4 GB currently used** (57%). That leaves about 13.6 GB free."),

    # ══════════════════════════════════════════════════════════════════
    # CLOCK — 3 examples (previously zero coverage)  (2099-2101)
    # ══════════════════════════════════════════════════════════════════

    # 2099: Simple time query
    _tc(2099, "What time is it?",
        "THOUGHT: G:get current time | OK | T:clock\n"
        "ACTION: clock\n"
        'ACTION_INPUT: {}'),

    # 2100: Date query
    _tc(2100, "What day of the week is it today?",
        "THOUGHT: G:get current day | OK | T:clock\n"
        "ACTION: clock\n"
        'ACTION_INPUT: {}'),

    # 2101: Time-dependent decision
    _tc(2101, "Is it late enough for me to call Japan? They're 14 hours ahead",
        "THOUGHT: G:check if good time to call Japan | N:current time | T:clock\n"
        "ACTION: clock\n"
        'ACTION_INPUT: {}\n'
        "OBSERVATION: 2026-03-06 09:15:00 CST (UTC-6)\n"
        "THOUGHT: G:Japan time check | H:here=9:15AM CST, Japan=+14h=11:15PM JST | OK ++\n"
        "ANSWER: It's currently **9:15 AM** here (CST), which makes it **11:15 PM in Japan** (JST). That's pretty late — you might want to wait until tomorrow morning, which would be around 5 PM your time."),

    # ══════════════════════════════════════════════════════════════════
    # CONTAINER_CONTROL — 4 examples (previously zero coverage) (2102-2105)
    # ══════════════════════════════════════════════════════════════════

    # 2102: List running containers
    _tc(2102, "What Docker containers are running?",
        "THOUGHT: G:list Docker containers | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "list", "target": "containers"}'),

    # 2103: Start a container
    _tc(2103, "Start up my Redis container",
        "THOUGHT: G:start Redis container | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "start", "target": "redis"}'),

    # 2104: Stop and remove a container
    _tc(2104, "Shut down the test database container and remove it",
        "THOUGHT: G:stop + remove test-db container | S:1/2 | N:stop first | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "stop", "target": "test-db"}\n'
        "OBSERVATION: Container test-db stopped.\n"
        "THOUGHT: G:remove container | S:2/2 | H:test-db stopped | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "remove", "target": "test-db"}'),

    # 2105: Run a command inside a container
    _tc(2105, "Check the logs of my nginx container",
        "THOUGHT: G:get nginx container logs | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "logs", "target": "nginx"}'),

    # ══════════════════════════════════════════════════════════════════
    # SOFTWARE_CONTROL — 4 examples (previously zero coverage) (2106-2109)
    # ══════════════════════════════════════════════════════════════════

    # 2106: Install an application
    _tc(2106, "Install Firefox",
        "THOUGHT: G:install Firefox via winget | OK | T:software_control\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "install", "package": "Mozilla.Firefox"}'),

    # 2107: Search for available packages
    _tc(2107, "Is there a good terminal emulator I can install?",
        "THOUGHT: G:search for terminal emulators | OK | T:software_control\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "search", "package": "terminal emulator"}'),

    # 2108: Uninstall an application
    _tc(2108, "Uninstall Cortana, I don't use it",
        "THOUGHT: G:uninstall Cortana | OK | T:software_control\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "uninstall", "package": "Cortana"}'),

    # 2109: Install then verify — software_control → shell chain
    _tc(2109, "Install Python 3.12 and confirm it works",
        "THOUGHT: G:install Python 3.12 + verify | S:1/2 | N:install first | T:software_control\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "install", "package": "Python.Python.3.12"}\n'
        "OBSERVATION: Successfully installed Python 3.12.3\n"
        "THOUGHT: G:verify Python install | S:2/2 | H:installed OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python --version && python -c \\"print(\'Hello from Python 3.12!\')\\""}\n'
        "OBSERVATION: Python 3.12.3\nHello from Python 3.12!\n"
        "THOUGHT: G:report | H:Python 3.12.3 installed+verified | OK ++\n"
        "ANSWER: **Python 3.12.3** is installed and working. `python --version` confirms it, and I ran a quick test print to verify."),

    # ══════════════════════════════════════════════════════════════════
    # USER_CREDENTIALS — 4 examples (previously zero coverage) (2110-2113)
    # ══════════════════════════════════════════════════════════════════

    # 2110: Look up a stored username
    _tc(2110, "What's my GitHub username?",
        "THOUGHT: G:get GitHub username | OK | T:user_credentials\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "get", "site": "github", "field": "username"}'),

    # 2111: Look up email for a service
    _tc(2111, "Which email did I use for my AWS account?",
        "THOUGHT: G:get AWS account email | OK | T:user_credentials\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "get", "site": "aws", "field": "email"}'),

    # 2112: Get user profile info
    _tc(2112, "What's my name in my profile?",
        "THOUGHT: G:get user profile name | OK | T:user_credentials\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "get", "site": "profile", "field": "name"}'),

    # 2113: Credentials + browser login chain
    _tc(2113, "Log me into my Spotify web player",
        "THOUGHT: G:login Spotify web | S:1/2 | N:get credentials first | T:user_credentials\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "get", "site": "spotify", "field": "login"}\n'
        "OBSERVATION: username: treyd_music, email: treyd@email.com\n"
        "THOUGHT: G:open Spotify login | S:2/2 | H:user=treyd_music | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "open", "url": "https://accounts.spotify.com/en/login"}'),

    # ══════════════════════════════════════════════════════════════════
    # UI_INSPECT — 4 examples (previously ~1 coverage)  (2114-2117)
    # ══════════════════════════════════════════════════════════════════

    # 2114: Inspect a window's element tree before interacting
    _tc(2114, "What buttons are available in the Notepad window?",
        "THOUGHT: G:find Notepad UI elements | OK | T:ui_inspect\n"
        "ACTION: ui_inspect\n"
        'ACTION_INPUT: {"window_name": "Notepad"}'),

    # 2115: ui_inspect → screen_interact chain (find then click)
    _tc(2115, "Click the 'File' menu in Notepad",
        "THOUGHT: G:click File menu in Notepad | N:find the element first | T:ui_inspect\n"
        "ACTION: ui_inspect\n"
        'ACTION_INPUT: {"window_name": "Notepad"}\n'
        "OBSERVATION: Window: Notepad\nElements:\n  MenuBar: [File, Edit, Format, View, Help]\n  File menu at (45, 32)\n  Edit area: TextBox at (960, 540)\n"
        "THOUGHT: G:click File | H:File menu at (45,32) | T:screen_interact\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 45, "y": 32}'),

    # 2116: Inspect a dialog box
    _tc(2116, "A dialog box just popped up, what are my options?",
        "THOUGHT: G:read dialog options | N:inspect UI tree | T:ui_inspect\n"
        "ACTION: ui_inspect\n"
        'ACTION_INPUT: {"window_name": ""}'),

    # 2117: ui_inspect for form field discovery
    _tc(2117, "I need to fill in a login form in the app, find the input fields",
        "THOUGHT: G:find login form fields | N:inspect UI elements | T:ui_inspect\n"
        "ACTION: ui_inspect\n"
        'ACTION_INPUT: {"window_name": "Login"}\n'
        "OBSERVATION: Window: Login\nElements:\n  TextBox 'Username' at (300, 200)\n  PasswordBox 'Password' at (300, 260)\n  Button 'Sign In' at (300, 320)\n"
        "THOUGHT: G:report form fields | H:username@(300,200),password@(300,260),signin@(300,320) | OK ++\n"
        "ANSWER: Found the login form:\n"
        "- **Username** field at (300, 200)\n"
        "- **Password** field at (300, 260)\n"
        "- **Sign In** button at (300, 320)\n\n"
        "Want me to fill it in? I'll need your credentials."),

    # ══════════════════════════════════════════════════════════════════
    # VERIFY_SCREEN — 4 examples (previously zero coverage)  (2118-2121)
    # ══════════════════════════════════════════════════════════════════

    # 2118: Simple visual check
    _tc(2118, "Is Chrome currently open on my screen?",
        "THOUGHT: G:check if Chrome is visible | OK | T:verify_screen\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "Is Google Chrome open and visible on the screen? Is there a Chrome window or tab bar visible?"}'),

    # 2119: Verify an action succeeded
    _tc(2119, "I just changed my wallpaper, did it actually change?",
        "THOUGHT: G:verify wallpaper changed | OK | T:verify_screen\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "What is the current desktop wallpaper? Has it recently changed? Describe what you see on the desktop background."}'),

    # 2120: Check for error states
    _tc(2120, "Are there any error messages or warnings on my screen right now?",
        "THOUGHT: G:scan screen for errors | OK | T:verify_screen\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "Are there any error dialogs, warning popups, crash notifications, or red/yellow error indicators visible anywhere on the screen?"}'),

    # 2121: Verify after multi-step automation
    _tc(2121, "Open Calculator, type 42 * 17, and tell me if it shows the result",
        "THOUGHT: G:open calc, compute, verify | S:1/3 | N:launch calc | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "calc"}\n'
        "OBSERVATION: Launched Calculator successfully.\n"
        "THOUGHT: G:type expression | S:2/3 | H:calc launched | T:screen_interact\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "type", "text": "42*17="}\n'
        "OBSERVATION: Typed text.\n"
        "THOUGHT: G:verify result | S:3/3 | H:expression entered | T:verify_screen\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "Is the Calculator app showing a result? What number is displayed? Does it show 714?"}'),

    # ══════════════════════════════════════════════════════════════════
    # CLIPBOARD — 2 examples (low existing coverage)  (2122-2123)
    # ══════════════════════════════════════════════════════════════════

    # 2122: Copy text to clipboard
    _tc(2122, "Put this on my clipboard: Hello, World!",
        "THOUGHT: G:copy text to clipboard | OK | T:clipboard\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "copy", "text": "Hello, World!"}'),

    # 2123: Read what's on clipboard
    _tc(2123, "What's currently on my clipboard?",
        "THOUGHT: G:read clipboard contents | OK | T:clipboard\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "paste"}'),

    # ══════════════════════════════════════════════════════════════════
    # AUDIO_CONTROL — 2 examples (low existing coverage)  (2124-2125)
    # ══════════════════════════════════════════════════════════════════

    # 2124: Set volume
    _tc(2124, "Turn the volume down to 30%",
        "THOUGHT: G:set volume to 30% | OK | T:audio_control\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "set_volume", "level": 30}'),

    # 2125: Mute audio
    _tc(2125, "Mute everything, I'm going into a meeting",
        "THOUGHT: G:mute system audio | OK | T:audio_control\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "mute"}'),

    # ══════════════════════════════════════════════════════════════════
    # DOCUMENT_CREATE — 2 examples (low existing coverage)  (2126-2127)
    # ══════════════════════════════════════════════════════════════════

    # 2126: Create a Word document
    _tc(2126, "Create a meeting notes document for today's standup",
        "THOUGHT: G:create meeting notes doc | OK | T:document_create\n"
        "ACTION: document_create\n"
        'ACTION_INPUT: {"action": "create", "path": "C:\\\\Users\\\\treyd\\\\Documents\\\\standup_notes_2026-03-06.docx", "title": "Standup Meeting Notes", "content": "Date: March 6, 2026\\n\\nAttendees:\\n- \\n\\nDiscussion:\\n- \\n\\nAction Items:\\n- \\n"}'),

    # 2127: Create a PDF report
    _tc(2127, "Make a PDF summary of my system info",
        "THOUGHT: G:PDF system report | S:1/2 | N:get system info first | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "hardware"}\n'
        "OBSERVATION: CPU: AMD Ryzen 9 7900X, RAM: 32 GB, GPU: AMD RX 7900 XT 20GB, Disk: 1TB NVMe\n"
        "THOUGHT: G:create PDF | S:2/2 | H:CPU=Ryzen9,RAM=32GB,GPU=7900XT,Disk=1TB | T:document_create\n"
        "ACTION: document_create\n"
        'ACTION_INPUT: {"action": "create", "path": "C:\\\\Users\\\\treyd\\\\Documents\\\\system_report.pdf", "title": "System Hardware Report", "content": "CPU: AMD Ryzen 9 7900X\\nRAM: 32 GB\\nGPU: AMD Radeon RX 7900 XT (20 GB VRAM)\\nStorage: 1 TB NVMe SSD\\n\\nGenerated: 2026-03-06"}'),

    # ══════════════════════════════════════════════════════════════════
    # MULTI-TOOL CHAINS — demonstrating STATE TRACKING  (2128-2137)
    # ══════════════════════════════════════════════════════════════════

    # 2128: clock → calculator → clipboard — time zone conversion chain
    _tc(2128, "What time is it in London right now? Copy the answer to my clipboard",
        "THOUGHT: G:London time → clipboard | S:1/3 | N:get local time | T:clock\n"
        "ACTION: clock\n"
        'ACTION_INPUT: {}\n'
        "OBSERVATION: 2026-03-06 14:30:00 CST (UTC-6)\n"
        "THOUGHT: G:London offset | S:2/3 | H:local=14:30 CST(UTC-6), London=UTC+0=+6h | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "14.5 + 6"}\n'
        "OBSERVATION: 20.5\n"
        "THOUGHT: G:copy London time | S:3/3 | H:London=20:30 | T:clipboard\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "copy", "text": "London time: 8:30 PM (20:30) GMT"}'),

    # 2129: system_map → software_control — check GPU then install driver
    _tc(2129, "Check my GPU and update the driver if needed",
        "THOUGHT: G:check GPU + update driver | S:1/2 | N:identify GPU | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "hardware"}\n'
        "OBSERVATION: GPU: AMD Radeon RX 7900 XT, Driver: 24.10.1\n"
        "THOUGHT: G:update AMD driver | S:2/2 | H:GPU=RX7900XT,driver=24.10.1 | T:software_control\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "install", "package": "AMD.RadeOnSoftware"}'),

    # 2130: user_credentials → browser_interact → verify_screen — login flow
    _tc(2130, "Log me into GitHub and verify I'm on my dashboard",
        "THOUGHT: G:GitHub login + verify | S:1/3 | N:get credentials | T:user_credentials\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "get", "site": "github", "field": "login"}\n'
        "OBSERVATION: username: TechWpj, email: treyd@users.noreply.github.com\n"
        "THOUGHT: G:open GitHub login | S:2/3 | H:user=TechWpj | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "open", "url": "https://github.com/login"}\n'
        "OBSERVATION: Page loaded.\n"
        "THOUGHT: G:verify dashboard | S:3/3 | H:login page open | T:verify_screen\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "Is the GitHub login page showing? Or am I already logged in and on the dashboard?"}'),

    # 2131: network_monitor → dns_intel → port_scanner — security audit chain
    _tc(2131, "Do a basic security check on my network — connectivity, DNS, and open ports",
        "THOUGHT: G:network security audit | S:1/3 | N:check connectivity | T:network_monitor\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "check"}\n'
        "OBSERVATION: Connected. Gateway: 192.168.1.1, External IP: 73.189.42.115, DNS: 8.8.8.8\n"
        "THOUGHT: G:DNS check | S:2/3 | H:IP=73.189.42.115,DNS=8.8.8.8 | T:dns_intel\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"target": "73.189.42.115", "check_type": "reverse"}\n'
        "OBSERVATION: Reverse DNS: 73-189-42-115.res.spectrum.com. No suspicious records.\n"
        "THOUGHT: G:port scan gateway | S:3/3 | H:gateway=192.168.1.1,rDNS=clean | T:port_scanner\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "192.168.1.1", "ports": "22,80,443,8080,8443"}'),

    # 2132: file_read → code_execute → file_write — ETL pipeline
    _tc(2132, "Read data.csv, calculate the average of the 'score' column, and save the result to summary.txt",
        "THOUGHT: G:read CSV → avg score → save | S:1/2 | N:read+process in code | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import csv\\nwith open(\'C:/Users/treyd/data.csv\') as f:\\n    reader = csv.DictReader(f)\\n    scores = [float(row[\'score\']) for row in reader]\\navg = sum(scores) / len(scores)\\nprint(f\'Average score: {avg:.2f} (n={len(scores)})\')\\nresult = f\'Average score: {avg:.2f}\\\\nSample size: {len(scores)}\'"}\n'
        "OBSERVATION: Average score: 87.34 (n=150)\n"
        "THOUGHT: G:save summary | S:2/2 | H:avg=87.34,n=150 | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\summary.txt", "content": "Average score: 87.34\\nSample size: 150\\nGenerated: 2026-03-06"}'),

    # 2133: ui_inspect → screen_interact → verify_screen — native app automation
    _tc(2133, "Click the 'New' button in File Explorer",
        "THOUGHT: G:click New button in Explorer | N:find the button location | T:ui_inspect\n"
        "ACTION: ui_inspect\n"
        'ACTION_INPUT: {"window_name": "File Explorer"}\n'
        "OBSERVATION: Window: File Explorer\nToolbar: [New (dropdown) at (120, 52), Cut, Copy, Paste, Rename, Delete]\n"
        "THOUGHT: G:click New | H:New button at (120,52) | T:screen_interact\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 120, "y": 52}\n'
        "OBSERVATION: Clicked.\n"
        "THOUGHT: G:verify dropdown opened | H:clicked New | T:verify_screen\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "Did a dropdown menu appear after clicking New in File Explorer? What options are shown?"}'),

    # 2134: encrypted_traffic → ids_scan — deep security analysis
    _tc(2134, "Check the TLS security of my company's site and run intrusion detection",
        "THOUGHT: G:TLS check + IDS scan | S:1/2 | N:TLS first | T:encrypted_traffic\n"
        "ACTION: encrypted_traffic\n"
        'ACTION_INPUT: {"target": "company.example.com", "action": "analyze"}\n'
        "OBSERVATION: TLS 1.3, ECDHE-RSA-AES256, cert expires 2026-09-01 (DigiCert), HSTS enabled\n"
        "THOUGHT: G:IDS scan | S:2/2 | H:TLS=1.3,HSTS=on,cert_ok | T:ids_scan\n"
        "ACTION: ids_scan\n"
        'ACTION_INPUT: {"action": "scan", "interface": "eth0"}'),

    # 2135: container_control → shell — container management workflow
    _tc(2135, "Start my dev database container and check if it's accepting connections",
        "THOUGHT: G:start dev-db + verify | S:1/2 | N:start container | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "start", "target": "dev-postgres"}\n'
        "OBSERVATION: Container dev-postgres started.\n"
        "THOUGHT: G:verify DB connection | S:2/2 | H:container running | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-NetConnection -ComputerName localhost -Port 5432 | Select-Object TcpTestSucceeded"}'),

    # 2136: academic_search → external_ai — research then summarize
    _tc(2136, "Find the latest papers on quantum error correction and summarize the key findings",
        "THOUGHT: G:quantum error correction papers + summary | S:1/2 | N:find papers | T:academic_search\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "quantum error correction 2025 2026", "source": "arxiv"}\n'
        "OBSERVATION: 1. 'Fault-Tolerant Quantum Computing with Topological Codes' (2025) — new threshold theorem\n"
        "2. 'Surface Code Optimization at Scale' (2025) — 10x reduction in qubit overhead\n"
        "3. 'Hybrid Classical-Quantum Error Correction' (2026) — real-time decoding\n"
        "THOUGHT: G:summarize | S:2/2 | H:3 papers found, key=threshold,10x reduction,realtime | T:external_ai\n"
        "ACTION: external_ai\n"
        'ACTION_INPUT: {"provider": "anthropic", "prompt": "Summarize these 3 quantum error correction papers concisely: 1) New fault-tolerance threshold theorem for topological codes, 2) Surface code optimization achieving 10x qubit overhead reduction, 3) Hybrid classical-quantum real-time decoding approach. Focus on practical implications."}'),

    # 2137: memory_search → web_search — check memory first, then fill gaps
    _tc(2137, "What was that Python library I used last week for data visualization?",
        "THOUGHT: G:recall Python viz library from last week | N:check memories | T:memory_search\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "Python data visualization library used recently"}\n'
        "OBSERVATION: Found: 2026-02-28 — User explored Plotly for interactive charts, installed plotly==5.22\n"
        "THOUGHT: G:report | H:library=Plotly v5.22, used Feb 28 | OK ++\n"
        "ANSWER: It was **Plotly** (version 5.22). You installed it on February 28th for interactive charts. Want me to open the Plotly docs or launch a notebook?"),

    # ══════════════════════════════════════════════════════════════════
    # PROACTIVE FAILURE HANDLING — SFT examples  (2138-2145)
    # ══════════════════════════════════════════════════════════════════

    # 2138: Retry with different tool after failure
    _tc(2138, "Open Wireshark",
        "THOUGHT: G:launch Wireshark | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Wireshark"}\n'
        "OBSERVATION: Error: Could not find application: Wireshark\n"
        "THOUGHT: G:launch Wireshark | H:XX:system_control(not found) | N:try shell fallback | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Command wireshark -ErrorAction SilentlyContinue | Select-Object Source; if (-not $?) { Get-ChildItem \\"C:/Program Files*\\" -Recurse -Name Wireshark.exe -ErrorAction SilentlyContinue | Select-Object -First 1 }"}'),

    # 2139: Search then report after failed fetch
    _tc(2139, "Get the content from https://internal.company.com/wiki",
        "THOUGHT: G:fetch internal wiki | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://internal.company.com/wiki", "extract_text": true}\n'
        "OBSERVATION: Error: Connection refused — internal domain not reachable from this network\n"
        "THOUGHT: G:wiki | H:XX:web_fetch(connection refused) | N:explain to user\n"
        "ANSWER: I can't reach `internal.company.com` — it's an internal domain that requires VPN or being on the corporate network. Are you connected to your company VPN? If so, I can try opening it in the browser instead."),

    # 2140: Verify after automated action
    _tc(2140, "Maximize Discord and make sure it's on the right monitor",
        "THOUGHT: G:maximize Discord on right monitor | S:1/3 | N:focus+snap | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "focus", "window_name": "Discord"}\n'
        "OBSERVATION: Focused Discord.\n"
        "THOUGHT: G:snap right monitor | S:2/3 | H:Discord focused | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "maximize", "window_name": "Discord"}\n'
        "OBSERVATION: Maximized Discord.\n"
        "THOUGHT: G:verify placement | S:3/3 | H:maximized | T:verify_screen\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "Is Discord maximized and on the right monitor? Is it taking up the full screen of one of the displays?"}'),

    # 2141: Diagnose before retrying
    _tc(2141, "pip install torch keeps failing",
        "THOUGHT: G:diagnose torch install failure | N:check Python env + disk space | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python --version; pip --version; Get-PSDrive C | Select-Object @{N=\'Free_GB\';E={[math]::Round($_.Free/1GB)}}; pip install torch 2>&1 | Select-Object -Last 5"}\n'
        "OBSERVATION: Python 3.12.3\npip 24.0\nFree_GB: 8\nERROR: Could not find a version that satisfies the requirement torch\n"
        "THOUGHT: G:diagnose | H:Python=3.12.3,pip=24.0,disk=8GB,error=no matching version | N:likely needs --index-url for PyTorch\n"
        "ANSWER: The standard `pip install torch` fails because PyTorch uses a custom package index. Here's the fix:\n\n"
        "```\npip install torch --index-url https://download.pytorch.org/whl/rocm6.0\n```\n\n"
        "(Using the ROCm wheel since you have an AMD GPU.) Also, 8 GB free disk space might be tight — PyTorch is ~2 GB. Want me to run the install with the correct index?"),

    # 2142: Permission escalation with explanation
    _tc(2142, "Edit my Windows hosts file to block ads",
        "THOUGHT: G:edit hosts file for ad blocking | N:needs admin access | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Add-Content C:\\\\Windows\\\\System32\\\\drivers\\\\etc\\\\hosts \\"0.0.0.0 ads.doubleclick.net\\" -ErrorAction Stop"}\n'
        "OBSERVATION: Error: Access to the path is denied.\n"
        "THOUGHT: G:edit hosts | H:XX:shell(access denied, needs admin) | N:inform user about elevation\n"
        "ANSWER: The hosts file requires **administrator privileges**. I can:\n\n"
        "1. **Open an elevated terminal** to make the change (you'll see a UAC prompt)\n"
        "2. **Generate the full ad-blocking hosts file** and you paste it in an admin Notepad\n"
        "3. **Install a proper ad blocker** like uBlock Origin instead — more maintainable\n\n"
        "Which approach do you prefer?"),

    # 2143: Network failure → diagnose connectivity
    _tc(2143, "Search for Rust tutorials",
        "THOUGHT: G:find Rust tutorials | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Rust programming tutorials beginner 2025"}\n'
        "OBSERVATION: Error: Network timeout — request failed after 10 seconds\n"
        "THOUGHT: G:Rust tutorials | H:XX:web_search(network timeout) | N:diagnose connectivity | T:network_monitor\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "check"}\n'
        "OBSERVATION: Status: Connected. Gateway: 192.168.1.1. DNS: 8.8.8.8 (responding). Bandwidth: 0.5 Mbps down\n"
        "THOUGHT: G:report | H:connected but 0.5Mbps=very slow | OK\n"
        "ANSWER: Your internet is connected but running extremely slow (**0.5 Mbps**). That's why the search timed out. Possible causes:\n"
        "- Another app hogging bandwidth (want me to check with `network_monitor`?)\n"
        "- ISP issue — try restarting your router\n"
        "- VPN throttling if one is active\n\n"
        "Want me to check what's using your bandwidth?"),

    # 2144: Partial success recovery
    _tc(2144, "Create a backup of my 3 config files: .bashrc, .gitconfig, and .vimrc",
        "THOUGHT: G:backup 3 config files | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "foreach ($f in \'.bashrc\',\'.gitconfig\',\'.vimrc\') { $src = Join-Path ~ $f; if (Test-Path $src) { Copy-Item $src ~/backups/$f -Force; Write-Host \\"Backed up: $f\\" } else { Write-Host \\"Missing: $f\\" } }"}\n'
        "OBSERVATION: Backed up: .bashrc\nBacked up: .gitconfig\nMissing: .vimrc\n"
        "THOUGHT: G:report backup results | H:2/3 backed up, .vimrc missing | OK\n"
        "ANSWER: Backed up **2 of 3** config files to `~/backups/`:\n"
        "- **.bashrc** — done\n"
        "- **.gitconfig** — done\n"
        "- **.vimrc** — file doesn't exist (do you use Neovim instead? That config would be in `~/.config/nvim/init.vim`)"),

    # 2145: Rate limit → suggest alternative
    _tc(2145, "Ask ChatGPT to write me a haiku about coding",
        "THOUGHT: G:external AI haiku request | OK | T:external_ai\n"
        "ACTION: external_ai\n"
        'ACTION_INPUT: {"provider": "openai", "prompt": "Write a haiku about coding."}\n'
        "OBSERVATION: Error: Rate limit exceeded. Retry after 45 seconds.\n"
        "THOUGHT: G:haiku | H:XX:external_ai(rate limited 45s) | N:offer alternatives\n"
        "ANSWER: OpenAI's API is rate-limited right now (45-second cooldown). I can:\n"
        "1. **Wait 45 seconds** and retry automatically\n"
        "2. **Ask Claude** instead (different provider, no cooldown)\n"
        "3. **Write one myself** from my training knowledge\n\n"
        "Which would you prefer?"),

    # ══════════════════════════════════════════════════════════════════
    # STATE TRACKING DEMONSTRATIONS — correct H: usage  (2146-2161)
    # ══════════════════════════════════════════════════════════════════

    # 2146: Progressive state — only carry forward what next step needs
    _tc(2146, "Find the weather, convert the temperature to Celsius, and create a note about it",
        "THOUGHT: G:weather→convert→note | S:1/3 | N:get weather | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "weather Austin Texas right now"}\n'
        "OBSERVATION: Austin, TX: 82°F, Partly Cloudy, Humidity 65%, Wind 12mph SW\n"
        "THOUGHT: G:convert to C | S:2/3 | H:temp=82°F | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "(82 - 32) * 5 / 9"}\n'
        "OBSERVATION: 27.777777777777778\n"
        "THOUGHT: G:create note | S:3/3 | H:Austin=82°F/27.8°C,partly_cloudy | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Documents\\\\weather_note.txt", "content": "Weather Note - March 6, 2026\\nAustin, TX: 82°F (27.8°C), Partly Cloudy\\nHumidity: 65%, Wind: 12 mph SW"}'),

    # 2147: State reset on topic change
    _tc(2147, "Actually, never mind the weather. What's my IP address?",
        "THOUGHT: G:get IP address | OK | T:network_monitor\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "check"}'),

    # 2148: @sN reference syntax in multi-step
    _tc(2148, "Search for a good Python IDE, find the download page, and open it",
        "THOUGHT: G:Python IDE→download→open | S:1/3 | N:search | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "best Python IDE 2025 free download"}\n'
        "OBSERVATION: 1. PyCharm Community — jetbrains.com/pycharm/download 2. VS Code — code.visualstudio.com\n"
        "THOUGHT: G:get download URL | S:2/3 | H:@s1=PyCharm at jetbrains.com/pycharm/download | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://www.jetbrains.com/pycharm/download/", "extract_text": true}\n'
        "OBSERVATION: Download PyCharm Community 2025.1 — Windows (.exe) link: https://download.jetbrains.com/...\n"
        "THOUGHT: G:open download page | S:3/3 | H:@s2=download URL confirmed | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "open", "url": "https://www.jetbrains.com/pycharm/download/"}'),

    # 2149: XX: notation for failed attempts
    _tc(2149, "Open the settings panel in this app",
        "THOUGHT: G:open settings panel | N:find the settings button | T:ui_inspect\n"
        "ACTION: ui_inspect\n"
        'ACTION_INPUT: {"window_name": ""}\n'
        "OBSERVATION: Window: MyApp\nElements: [Home, Profile, About] — no Settings found\n"
        "THOUGHT: G:find settings | H:XX:ui_inspect(no Settings in toolbar) | N:try gear icon or menu | T:screen_interact\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "find_text", "text": "Settings"}'),

    # 2150: ++ notation for completed sub-goals
    _tc(2150, "Install git, configure my name and email, and create a new repo",
        "THOUGHT: G:install git→config→init repo | S:1/3 | N:install | T:software_control\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "install", "package": "Git.Git"}\n'
        "OBSERVATION: Git 2.44.0 installed successfully.\n"
        "THOUGHT: G:configure git | S:2/3 | H:git installed ++ | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git config --global user.name \\"treyd\\" && git config --global user.email \\"treyd@email.com\\" && echo \\"Git configured\\""}\n'
        "OBSERVATION: Git configured\n"
        "THOUGHT: G:init repo | S:3/3 | H:git installed ++, config ++ | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "mkdir ~/projects/new-repo && cd ~/projects/new-repo && git init"}'),

    # 2151: S:N/M progress tracking in long chain
    _tc(2151, "Check my system, check my network, check my disk, and give me a health report",
        "THOUGHT: G:system health report | S:1/4 | N:hardware check | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "hardware"}\n'
        "OBSERVATION: CPU: Ryzen 9 7900X (12% usage), RAM: 32GB (18GB used), GPU: RX 7900 XT, Temp: 62°C\n"
        "THOUGHT: G:health report | S:2/4 | H:CPU=12%,RAM=56%,temp=62C | T:network_monitor\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "bandwidth"}\n'
        "OBSERVATION: Download: 480 Mbps, Upload: 45 Mbps, Latency: 12ms\n"
        "THOUGHT: G:health report | S:3/4 | H:net=480/45Mbps,12ms | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PSDrive C | Select-Object @{N=\'Used_GB\';E={[math]::Round($_.Used/1GB)}}, @{N=\'Free_GB\';E={[math]::Round($_.Free/1GB)}}"}\n'
        "OBSERVATION: Used_GB: 847  Free_GB: 153\n"
        "THOUGHT: G:compile report | S:4/4 | H:disk=153GB free | OK ++\n"
        "ANSWER: **System Health Report:**\n\n"
        "| Component | Status | Details |\n"
        "|-----------|--------|---------|"
        "\n| CPU | Good | 12% usage, 62°C |"
        "\n| RAM | OK | 18/32 GB used (56%) |"
        "\n| Network | Excellent | 480 Mbps down, 12ms latency |"
        "\n| Disk | Watch | 153 GB free (15%) — consider cleanup |\n\n"
        "Overall: **Healthy**, but disk space is getting low. Want me to find large files to clean up?"),

    # 2152: Concise H: after a long observation
    _tc(2152, "What Python packages do I have installed?",
        "THOUGHT: G:list Python packages | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip list --format=columns 2>$null | Select-Object -First 20; Write-Host \\"...\\" ; pip list 2>$null | Measure-Object | Select-Object -ExpandProperty Count"}\n'
        "OBSERVATION: Package          Version\n"
        "numpy            1.26.4\n"
        "pandas           2.2.0\n"
        "torch            2.3.0\n"
        "[...20 shown...]\n"
        "142\n"
        "THOUGHT: G:report | H:142 pkgs, key=numpy,pandas,torch | OK ++\n"
        "ANSWER: You have **142 Python packages** installed. Key ones:\n"
        "- numpy 1.26.4, pandas 2.2.0, torch 2.3.0\n\n"
        "Want the full list, or looking for a specific package?"),

    # 2153: Data-focused H: — tracking a file path through steps
    _tc(2153, "Find the biggest log file on my system and show me the errors in it",
        "THOUGHT: G:find biggest log→show errors | S:1/2 | N:find it | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Windows\\\\Logs -Recurse -File -ErrorAction SilentlyContinue | Sort-Object Length -Descending | Select-Object -First 1 FullName, @{N=\'MB\';E={[math]::Round($_.Length/1MB)}}"}\n'
        "OBSERVATION: FullName: C:\\Windows\\Logs\\CBS\\CBS.log  MB: 38\n"
        "THOUGHT: G:show errors in log | S:2/2 | H:log=C:/Windows/Logs/CBS/CBS.log(38MB) | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Select-String -Path C:\\\\Windows\\\\Logs\\\\CBS\\\\CBS.log -Pattern \\"Error|Failed\\" | Select-Object -Last 10 LineNumber, Line"}'),

    # 2154: Clean topic boundary — no state leakage between requests
    _tc(2154, "Play some music",
        "THOUGHT: G:play music | OK | T:audio_control\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "play"}'),

    # 2155: Multi-step with error, concise XX: tracking
    _tc(2155, "Take a screenshot of my desktop and email it to myself",
        "THOUGHT: G:screenshot→email | S:1/2 | N:capture | T:screen_capture\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {}\n'
        "OBSERVATION: Screenshot saved: C:\\Users\\treyd\\screenshots\\capture_2026-03-06.png\n"
        "THOUGHT: G:email screenshot | S:2/2 | H:file=capture_2026-03-06.png | N:get email, compose | T:user_credentials\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "get", "site": "profile", "field": "email"}\n'
        "OBSERVATION: treyd@email.com\n"
        "THOUGHT: G:send email | H:file=capture.png,email=treyd@email.com | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Send-MailMessage -From treyd@email.com -To treyd@email.com -Subject \\"Desktop Screenshot\\" -Body \\"Attached.\\" -Attachments C:\\\\Users\\\\treyd\\\\screenshots\\\\capture_2026-03-06.png -SmtpServer smtp.gmail.com -Port 587 -UseSsl -Credential (Get-Credential)"}'),

    # 2156: document_create with rich content after research
    _tc(2156, "Research the top 3 programming languages for 2026 and create a Word doc summary",
        "THOUGHT: G:research langs→create doc | S:1/2 | N:search | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "top programming languages 2026 ranking"}\n'
        "OBSERVATION: 1. Python (AI/ML dominance), 2. TypeScript (web standard), 3. Rust (systems + safety)\n"
        "THOUGHT: G:create doc | S:2/2 | H:top3=Python,TypeScript,Rust | T:document_create\n"
        "ACTION: document_create\n"
        'ACTION_INPUT: {"action": "create", "path": "C:\\\\Users\\\\treyd\\\\Documents\\\\top_languages_2026.docx", "title": "Top Programming Languages 2026", "content": "1. Python\\nDominating AI/ML, data science, and automation. The #1 language for the 4th consecutive year.\\n\\n2. TypeScript\\nNow the web development standard, surpassing plain JavaScript in new projects.\\n\\n3. Rust\\nGrowing rapidly in systems programming, WebAssembly, and safety-critical applications."}'),

    # 2157: container + network check chain
    _tc(2157, "Start my web server container and check if port 80 is reachable",
        "THOUGHT: G:start webserver + verify port 80 | S:1/2 | N:start container | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "start", "target": "nginx-server"}\n'
        "OBSERVATION: Container nginx-server started.\n"
        "THOUGHT: G:verify port 80 | S:2/2 | H:nginx started | T:port_scanner\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "localhost", "ports": "80,443"}'),

    # 2158: file operations chain with state tracking
    _tc(2158, "Read my todo.txt, add 'Review PR #42' to it, then delete the old todo_backup.txt",
        "THOUGHT: G:read todo→append→delete backup | S:1/3 | N:read current | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\todo.txt"}\n'
        "OBSERVATION: - Fix login bug\n- Update docs\n- Deploy v2.1\n"
        "THOUGHT: G:append task | S:2/3 | H:3 existing items | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\todo.txt", "content": "- Fix login bug\\n- Update docs\\n- Deploy v2.1\\n- Review PR #42\\n"}\n'
        "OBSERVATION: File written.\n"
        "THOUGHT: G:delete backup | S:3/3 | H:todo updated ++ | T:file_delete\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\todo_backup.txt"}'),

    # 2159: window management + clipboard chain
    _tc(2159, "Copy the URL from Chrome's address bar and paste it into Notepad",
        "THOUGHT: G:copy Chrome URL→paste in Notepad | S:1/3 | N:focus Chrome first | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "focus", "window_name": "Chrome"}\n'
        "OBSERVATION: Focused Chrome.\n"
        "THOUGHT: G:copy URL | S:2/3 | H:Chrome focused | T:screen_interact\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "hotkey", "key": "ctrl+l"}\n'
        "OBSERVATION: Address bar selected.\n"
        "THOUGHT: G:copy + switch to Notepad | H:address bar selected | T:screen_interact\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "hotkey", "key": "ctrl+c"}\n'
        "OBSERVATION: Copied.\n"
        "THOUGHT: G:paste in Notepad | S:3/3 | H:URL copied | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "focus", "window_name": "Notepad"}\n'
        "OBSERVATION: Focused Notepad.\n"
        "THOUGHT: G:paste | H:Notepad focused | T:screen_interact\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "hotkey", "key": "ctrl+v"}'),

    # 2160: memory_search first, web_search fallback
    _tc(2160, "What's that recipe I saved for pasta carbonara?",
        "THOUGHT: G:find saved carbonara recipe | N:check memories first | T:memory_search\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "pasta carbonara recipe"}\n'
        "OBSERVATION: Found: Classic Carbonara — 200g guanciale, 4 eggs, 100g pecorino, 400g spaghetti. No cream.\n"
        "THOUGHT: G:report recipe | H:recipe found in memory | OK ++\n"
        "ANSWER: Here's your saved **Pasta Carbonara** recipe:\n\n"
        "**Ingredients:**\n"
        "- 400g spaghetti\n"
        "- 200g guanciale\n"
        "- 4 eggs\n"
        "- 100g pecorino romano\n\n"
        "**Key rule:** No cream! The sauce comes from eggs + cheese + pasta water only."),

    # 2161: Full security audit chain with concise state
    _tc(2161, "Run a full security audit: check certificates, scan ports, and run IDS",
        "THOUGHT: G:security audit: TLS→ports→IDS | S:1/3 | N:TLS check | T:encrypted_traffic\n"
        "ACTION: encrypted_traffic\n"
        'ACTION_INPUT: {"target": "myserver.com", "action": "analyze"}\n'
        "OBSERVATION: TLS 1.3, AES-256-GCM, cert valid 2025-01 to 2027-01 (Let's Encrypt), HSTS on, OCSP stapled\n"
        "THOUGHT: G:port scan | S:2/3 | H:TLS=OK,cert_valid_2027 | T:port_scanner\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "myserver.com", "ports": "1-1024"}\n'
        "OBSERVATION: Open: 22(SSH), 80(HTTP→301), 443(HTTPS). All others closed.\n"
        "THOUGHT: G:IDS scan | S:3/3 | H:ports=22,80,443 only | T:ids_scan\n"
        "ACTION: ids_scan\n"
        'ACTION_INPUT: {"action": "scan", "interface": "eth0"}\n'
        "OBSERVATION: No intrusion indicators detected. 0 alerts in last 24h.\n"
        "THOUGHT: G:compile audit report | H:TLS=OK,ports=3(clean),IDS=clear | OK ++\n"
        "ANSWER: **Security Audit — myserver.com:**\n\n"
        "| Check | Status | Details |\n"
        "|-------|--------|---------|"
        "\n| TLS | Pass | TLS 1.3, AES-256-GCM, cert valid until 2027 |"
        "\n| Ports | Pass | Only 22, 80, 443 open (HTTP redirects to HTTPS) |"
        "\n| IDS | Pass | No intrusion indicators, 0 alerts in 24h |\n\n"
        "**Overall: Clean.** Your server has a solid security posture."),
]
