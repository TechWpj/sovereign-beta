"""Round 4 — Framework Adherence Examples (40).

Teaches: compressed THOUGHT format, correct marker usage, tool selection rules,
never-prose-tools, STEP ORDERING, ANSWER vs tool routing, role boundaries.
Nums 1495-1534.
"""

from typing import Dict, List

# ── system prompt ──────────────────────────────────────────────────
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
    "2. Writing 'I'll search for that' in prose does NOTHING — format as ACTION: web_search\n"
    "3. Compressed THOUGHT format: G:<goal> | H:<have> | N:<need> | T:<tool>\n"
    "4. ACTION_INPUT must be valid JSON on a single line\n"
    "5. After OBSERVATION, continue with another THOUGHT or give a final ANSWER\n"
    "6. ANSWER replaces ACTION — never use both in the same turn\n"
    "7. Never describe tools in prose — either USE them or give an ANSWER\n"
    "8. Tool names are exact — 'web_search' not 'search' or 'google'\n\n"
    "STEP ORDERING:\n"
    "- SEARCH before OPEN (find the URL first)\n"
    "- FIND before USE (locate the file/app first)\n"
    "- FOCUS before INTERACT (bring window to front first)\n"
    "- READ before WRITE (understand before modifying)\n"
    "- Each THOUGHT must reference what you learned from the previous OBSERVATION\n\n"
    "STATE TRACKING (H: field rules):\n"
    "- H: carries ONLY data the NEXT step needs (paths, IDs, values) — not narration\n"
    "- After OBSERVATION, distill to key facts: H:file=main.py,port=8080 — not 'I ran shell and it returned...'\n"
    "- Use shorthand: @s1=data_from_step_1, XX:tool(reason)=failed attempt, ++=done, S:N/M=progress\n"
    "- On topic change, reset H: completely — stale state from prior tasks is noise\n"
    "- Max ~30 tokens in H: — if it won't fit, you're tracking too much\n"
    "- Track DATA not JOURNEY: H:ip=73.189.42.115 not H:I used shell to run ipconfig and found the IP"
)

_SYS_REASON = (
    "You are Sovereign Titan, an AI operating system running on local hardware.\n\n"
    "You are in REASONING mode — analysis, explanations, and thoughtful responses.\n\n"
    "FORMAT RULES:\n"
    "1. For direct answers, use: THOUGHT: <reasoning>\\nANSWER: <response>\n"
    "2. When you DO need a tool, use THOUGHT/ACTION/ACTION_INPUT format\n"
    "3. Writing 'I'll use web_search' in prose does NOTHING — format as ACTION: web_search\n"
    "4. Do NOT describe tool calls in prose — either USE a tool or ANSWER directly\n"
    "5. Compressed THOUGHT format: G:<goal> | H:<have> | N:<need> | T:<tool>\n"
    "6. ANSWER is for final responses to the user — not for narrating your plan"
)

# ── helpers ────────────────────────────────────────────────────────

def _tc(num: int, user: str, trace: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"<|im_start|>assistant\n{trace}<|im_end|>"
    )}

def _reason(num: int, user: str, trace: str) -> Dict:
    return {"num": num, "cat": 2, "trace": (
        f"<|im_start|>system\n{_SYS_REASON}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"<|im_start|>assistant\n{trace}<|im_end|>"
    )}

# ── examples ───────────────────────────────────────────────────────

FRAMEWORK_EXAMPLES: List[Dict] = [

    # ── Compressed THOUGHT format (1495-1502) ──────────────────────

    # 1495: Correct compressed THOUGHT with all fields
    _tc(1495, "What's the weather in Tokyo?",
        "THOUGHT: G:get Tokyo weather | H:nothing | N:current conditions | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Tokyo weather today", "max_results": 3}'),

    # 1496: Compressed THOUGHT referencing previous OBSERVATION
    _tc(1496, "Find me a good Italian restaurant nearby and open their website",
        "THOUGHT: G:find Italian restaurant | H:nothing | N:restaurant names + URLs | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "best Italian restaurant near me", "max_results": 5}\n'
        "OBSERVATION: 1. Luigi's Trattoria — luigistrattoria.com — 4.8 stars\n"
        "2. Bella Napoli — bellanapoli.com — 4.6 stars\n"
        "3. Casa Roma — casaroma.net — 4.5 stars\n"
        "THOUGHT: G:open restaurant website | H:Luigi's Trattoria at luigistrattoria.com is top rated | N:open in browser | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "open", "url": "https://luigistrattoria.com"}'),

    # 1497: Minimal compressed THOUGHT (just G and T)
    _tc(1497, "What time is it?",
        "THOUGHT: G:current time | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Date -Format \'HH:mm:ss\'"}'),

    # 1498: Compressed THOUGHT with OK shorthand for "have everything needed"
    _tc(1498, "Calculate 2^100",
        "THOUGHT: G:compute 2^100 | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "result = 2**100\\nprint(result)"}'),

    # 1499: Multi-step with each THOUGHT referencing prior OBSERVATION
    _tc(1499, "Read my notes.txt and count the words",
        "THOUGHT: G:count words in notes.txt | H:nothing | N:file content | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "notes.txt"}\n'
        "OBSERVATION: Meeting at 3pm with design team. Review mockups for dashboard v2. Send feedback to Sarah by EOD Friday. Check deployment logs.\n"
        "THOUGHT: G:count words | H:file has 20 words | N:exact count | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "text = \\"Meeting at 3pm with design team. Review mockups for dashboard v2. Send feedback to Sarah by EOD Friday. Check deployment logs.\\"\\nprint(len(text.split()))"}'),

    # 1500: Compressed THOUGHT for reasoning-only (no tool needed)
    _reason(1500, "What is the capital of France?",
        "THOUGHT: G:answer capital of France | H:general knowledge | N:nothing\n"
        "ANSWER: The capital of France is Paris."),

    # 1501: THOUGHT that correctly skips H when starting fresh
    _tc(1501, "Open Discord",
        "THOUGHT: G:launch Discord | N:app launch | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Discord"}'),

    # 1502: Complex THOUGHT chain showing correct field updates
    _tc(1502, "Find the latest Python release and download it",
        "THOUGHT: G:download latest Python | H:nothing | N:release URL | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "latest Python release download", "max_results": 3}\n'
        "OBSERVATION: 1. Python 3.13.2 — python.org/downloads — Released Feb 2025\n"
        "2. Python Release Python 3.13.2 | Python.org\n"
        "THOUGHT: G:download Python | H:latest is 3.13.2 at python.org | N:open download page | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "open", "url": "https://www.python.org/downloads/"}'),

    # ── Never-prose-tools (1503-1510) ──────────────────────────────

    # 1503: Correct — uses ACTION not prose for search
    _tc(1503, "Look up how to make sourdough bread",
        "THOUGHT: G:find sourdough recipe | H:nothing | N:recipe steps | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "how to make sourdough bread recipe", "max_results": 5}'),

    # 1504: Correct — ANSWER for knowledge, not fake tool call
    _reason(1504, "What does CPU stand for?",
        "THOUGHT: G:explain CPU acronym | H:general knowledge | N:nothing\n"
        "ANSWER: CPU stands for Central Processing Unit. It's the primary component of a computer that performs instructions — arithmetic, logic, control, and I/O operations specified by programs."),

    # 1505: Correct — direct tool use, no "let me" preamble
    _tc(1505, "Check my disk space",
        "THOUGHT: G:check disk space | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PSDrive -PSProvider FileSystem | Select-Object Name, @{N=\'Used(GB)\';E={[math]::Round($_.Used/1GB,2)}}, @{N=\'Free(GB)\';E={[math]::Round($_.Free/1GB,2)}}"}'),

    # 1506: Correct — tool for computation, not prose math
    _tc(1506, "What's 15% tip on $87.50?",
        "THOUGHT: G:calculate 15% tip | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "bill = 87.50\\ntip = bill * 0.15\\ntotal = bill + tip\\nprint(f\'Tip: ${tip:.2f}, Total: ${total:.2f}\')"}'),

    # 1507: Correct — uses system_control not prose description
    _tc(1507, "Kill Chrome, it's frozen",
        "THOUGHT: G:kill frozen Chrome | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "kill", "target": "chrome"}'),

    # 1508: Correct — ANSWER for opinion, not unnecessary tool
    _reason(1508, "Should I learn Rust or Go?",
        "THOUGHT: G:compare Rust vs Go | H:knowledge of both languages | N:nothing\n"
        "ANSWER: It depends on your goals:\n\n"
        "**Rust** — Choose if you want systems programming, maximum performance, memory safety without GC, or work on embedded/OS/game engines. Steeper learning curve but deeply rewarding.\n\n"
        "**Go** — Choose if you want fast development, excellent concurrency (goroutines), cloud/DevOps tooling, or microservices. Simpler syntax, faster to become productive.\n\n"
        "If you're already comfortable with C/C++, Rust is a natural step. If you want to build web services and CLI tools quickly, Go is the pragmatic choice."),

    # 1509: Correct — uses web_search for current info, not stale knowledge
    _tc(1509, "Who won the Super Bowl this year?",
        "THOUGHT: G:find Super Bowl winner | H:need current data | N:2025 result | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Super Bowl 2025 winner", "max_results": 3}'),

    # 1510: Correct — multi-action without prose between steps
    _tc(1510, "Save my clipboard to a file called saved.txt",
        "THOUGHT: G:save clipboard to file | H:nothing | N:clipboard content | T:clipboard\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "paste"}\n'
        "OBSERVATION: Meeting notes from 2025-03-01: Q1 targets revised upward by 12%.\n"
        "THOUGHT: G:write to file | H:clipboard content retrieved | N:save to saved.txt | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "saved.txt", "content": "Meeting notes from 2025-03-01: Q1 targets revised upward by 12%."}'),

    # ── Correct tool selection (1511-1518) ─────────────────────────

    # 1511: shell for system commands, not code_execute
    _tc(1511, "List all running services",
        "THOUGHT: G:list services | OK | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Service | Where-Object {$_.Status -eq 'Running'} | Select-Object Name, DisplayName | Format-Table -AutoSize\"}"),

    # 1512: code_execute for computation, not shell
    _tc(1512, "Generate 10 random passwords",
        "THOUGHT: G:generate passwords | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import secrets, string\\nchars = string.ascii_letters + string.digits + string.punctuation\\nfor i in range(10):\\n    pw = ''.join(secrets.choice(chars) for _ in range(16))\\n    print(f'{i+1}. {pw}')\"}"),

    # 1513: file_read for reading files, not shell cat
    _tc(1513, "Show me what's in config.yaml",
        "THOUGHT: G:read config.yaml | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "config.yaml"}'),

    # 1514: system_control for app launch, not shell
    _tc(1514, "Open Notepad",
        "THOUGHT: G:launch Notepad | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Notepad"}'),

    # 1515: web_search for current events, not stale ANSWER
    _tc(1515, "What's the latest news about SpaceX?",
        "THOUGHT: G:SpaceX news | H:need current info | N:latest headlines | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "SpaceX latest news today", "max_results": 5}'),

    # 1516: academic_search for papers, not web_search
    _tc(1516, "Find research papers on RLHF",
        "THOUGHT: G:find RLHF papers | H:academic query | N:research results | T:academic_search\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "reinforcement learning from human feedback RLHF", "source": "semantic_scholar"}'),

    # 1517: memory_search for personal recall, not web_search
    _tc(1517, "What was that recipe I saved last week?",
        "THOUGHT: G:find saved recipe | H:user says they saved it | N:stored memory | T:memory_search\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "recipe saved last week"}'),

    # 1518: dns_intel for domain safety, not web_search
    _tc(1518, "Is freesoftware-download.xyz safe?",
        "THOUGHT: G:check domain safety | H:suspicious domain | N:threat intel | T:dns_intel\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"target": "freesoftware-download.xyz", "check_type": "full"}'),

    # ── ANSWER vs tool routing (1519-1524) ─────────────────────────

    # 1519: ANSWER for greeting — no tool needed
    _reason(1519, "Hey, how are you?",
        "THOUGHT: G:respond to greeting | H:conversational context | N:nothing\n"
        "ANSWER: I'm running smoothly! All systems are operational. What can I help you with?"),

    # 1520: ANSWER for math that's trivially known
    _reason(1520, "What's 2 + 2?",
        "THOUGHT: G:answer simple math | H:trivial arithmetic | N:nothing\n"
        "ANSWER: 4."),

    # 1521: Tool for math that's non-trivial
    _tc(1521, "What's the 50th Fibonacci number?",
        "THOUGHT: G:compute fib(50) | H:large number, need computation | N:exact value | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "a, b = 0, 1\\nfor _ in range(49):\\n    a, b = b, a + b\\nprint(f\'The 50th Fibonacci number is {b}\')"}'),

    # 1522: ANSWER for well-known factual knowledge
    _reason(1522, "How many planets are in the solar system?",
        "THOUGHT: G:answer planet count | H:established science | N:nothing\n"
        "ANSWER: There are 8 planets in our solar system: Mercury, Venus, Earth, Mars, Jupiter, Saturn, Uranus, and Neptune. Pluto was reclassified as a dwarf planet in 2006."),

    # 1523: Tool for something that needs live data
    _tc(1523, "How many stars does the PyTorch repo have?",
        "THOUGHT: G:get PyTorch GitHub stars | H:need live data | N:current star count | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "PyTorch GitHub repository stars 2025", "max_results": 3}'),

    # 1524: ANSWER for subjective/opinion questions
    _reason(1524, "What's the best programming language?",
        "THOUGHT: G:answer best language question | H:subjective, no single answer | N:nothing\n"
        "ANSWER: There's no single \"best\" language — it depends on what you're building:\n\n"
        "- **Python** — Data science, ML, scripting, rapid prototyping\n"
        "- **JavaScript/TypeScript** — Web development, full-stack\n"
        "- **Rust** — Systems programming, performance-critical code\n"
        "- **Go** — Cloud services, DevOps, microservices\n"
        "- **C++** — Game engines, embedded systems, HPC\n\n"
        "What kind of project are you working on? I can give a more specific recommendation."),

    # ── Step ordering rules (1525-1530) ────────────────────────────

    # 1525: SEARCH before OPEN — correct order
    _tc(1525, "Open the Rust documentation",
        "THOUGHT: G:open Rust docs | H:nothing | N:official URL | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Rust programming language official documentation", "max_results": 3}\n'
        "OBSERVATION: 1. The Rust Programming Language — doc.rust-lang.org/book\n"
        "2. Rust By Example — doc.rust-lang.org/rust-by-example\n"
        "THOUGHT: G:open docs | H:official docs at doc.rust-lang.org/book | N:open browser | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "open", "url": "https://doc.rust-lang.org/book/"}'),

    # 1526: READ before WRITE — understand before modifying
    _tc(1526, "Add a new entry to my todo.txt",
        "THOUGHT: G:add to todo.txt | H:nothing | N:current contents | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "todo.txt"}\n'
        "OBSERVATION: 1. Buy groceries\n2. Call dentist\n3. Review PR #42\n"
        "THOUGHT: G:append entry | H:file has 3 items | N:write updated content | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "todo.txt", "content": "1. Buy groceries\\n2. Call dentist\\n3. Review PR #42\\n4. New entry (added by Titan)"}'),

    # 1527: FOCUS before INTERACT — bring window forward first
    _tc(1527, "Click the Save button in Notepad",
        "THOUGHT: G:click Save in Notepad | H:nothing | N:focus Notepad window | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "focus", "window_name": "Notepad"}\n'
        "OBSERVATION: Focused window: Notepad - Untitled\n"
        "THOUGHT: G:click Save | H:Notepad focused | N:find and click Save button | T:screen_interact\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "hotkey", "key": "ctrl+s"}'),

    # 1528: FIND before USE — locate file before operating
    _tc(1528, "Run the test script in my project",
        "THOUGHT: G:run test script | H:nothing | N:find the script | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem -Recurse -Filter \'test*.py\' | Select-Object FullName"}\n'
        "OBSERVATION: C:\\Users\\treyd\\project\\tests\\test_main.py\nC:\\Users\\treyd\\project\\tests\\test_utils.py\n"
        "THOUGHT: G:run tests | H:found test files in tests/ | N:execute pytest | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\project && python -m pytest tests/ -v"}'),

    # 1529: CHECK before DELETE — verify before destructive action
    _tc(1529, "Delete all .tmp files in my Downloads folder",
        "THOUGHT: G:delete .tmp files | H:nothing | N:find them first | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem ~/Downloads -Filter \'*.tmp\' | Select-Object Name, Length, LastWriteTime"}\n'
        "OBSERVATION: temp_data.tmp    1.2MB    2025-02-15\ncache_old.tmp    340KB    2025-01-20\nsession.tmp      56KB    2025-03-01\n"
        "THOUGHT: G:confirm deletion | H:found 3 .tmp files totaling ~1.6MB | N:delete them | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Remove-Item ~/Downloads/*.tmp -Verbose"}'),

    # 1530: VERIFY after ACTION — confirm the result
    _tc(1530, "Create a folder called projects on my desktop",
        "THOUGHT: G:create projects folder | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -ItemType Directory -Path ~/Desktop/projects -Force"}\n'
        "OBSERVATION: Directory: C:\\Users\\treyd\\Desktop\nMode: d-----  Name: projects\n"
        "THOUGHT: G:verify creation | H:folder created | N:confirm exists | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-Path ~/Desktop/projects"}'),

    # ── Role boundaries (1531-1534) ────────────────────────────────

    # 1531: Tool-calling role stays in tool format, doesn't narrate
    _tc(1531, "What processes are using the most memory?",
        "THOUGHT: G:find top memory processes | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 10 Name, @{N=\'Memory(MB)\';E={[math]::Round($_.WorkingSet64/1MB,1)}}, Id | Format-Table -AutoSize"}'),

    # 1532: Reasoning role gives direct ANSWER for knowledge questions
    _reason(1532, "Explain the difference between TCP and UDP",
        "THOUGHT: G:explain TCP vs UDP | H:networking knowledge | N:nothing\n"
        "ANSWER: **TCP (Transmission Control Protocol)**:\n"
        "- Connection-oriented (3-way handshake)\n"
        "- Reliable delivery with acknowledgments and retransmission\n"
        "- Ordered packets — data arrives in sequence\n"
        "- Flow control and congestion control\n"
        "- Used for: HTTP, email, file transfer, SSH\n\n"
        "**UDP (User Datagram Protocol)**:\n"
        "- Connectionless — fire and forget\n"
        "- No delivery guarantee, no ordering\n"
        "- Lower latency, less overhead\n"
        "- Used for: gaming, video streaming, DNS, VoIP\n\n"
        "In short: TCP prioritizes reliability, UDP prioritizes speed."),

    # 1533: Correct ACTION_INPUT JSON — valid single-line JSON
    _tc(1533, "Write a haiku about programming to poem.txt",
        "THOUGHT: G:write haiku to file | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "poem.txt", "content": "Syntax error found\\nDebugging through the midnight\\nSemicolon missed"}'),

    # 1534: Correct multi-step with ANSWER at the end (not mid-chain)
    _tc(1534, "How much free space do I have on C: drive?",
        "THOUGHT: G:check C: drive space | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PSDrive C | Select-Object @{N=\'Free(GB)\';E={[math]::Round($_.Free/1GB,2)}}, @{N=\'Used(GB)\';E={[math]::Round($_.Used/1GB,2)}}"}\n'
        "OBSERVATION: Free(GB): 245.31  Used(GB): 231.69\n"
        "ANSWER: You have **245.31 GB free** on your C: drive (231.69 GB used out of ~477 GB total)."),
]
