"""Round 4 — Framework Adherence Examples (40).

Teaches: cognitive loop format, correct marker usage, tool selection rules,
never-prose-tools, STEP ORDERING, ANSWER vs tool routing, role boundaries.
Nums 1495-1534.

Updated to use the shared R5 cognitive loop format from r5_common.py.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, _SYS_REASONING as _SYS_REASON
from r5_common import tc as _tc, r as _reason

# ── examples ───────────────────────────────────────────────────────

FRAMEWORK_EXAMPLES: List[Dict] = [

    # ── Cognitive loop format (1495-1502) ──────────────────────────

    # 1495: Single-step tool call with full cognitive loop
    _tc(1495, "What's the weather in Tokyo?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- weather is real-time data, not in training weights\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current Tokyo weather. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch a weather API endpoint. (Risk: Medium, needs specific URL)\n"
        "Selection: Option A --- general search is most reliable for current conditions.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: web_search returns 3 results with Tokyo temperature and conditions.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Tokyo weather today", "max_results": 3}'),

    # 1496: Multi-step with Error Delta between steps
    _tc(1496, "Find me a good Italian restaurant nearby and open their website",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- restaurant availability is location-specific real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for Italian restaurants near me. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch a restaurant review site directly. (Risk: Medium, needs URL)\n"
        "Selection: Option A --- search finds top-rated results with URLs.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: web_search returns restaurant names, ratings, and website URLs.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "best Italian restaurant near me", "max_results": 5}\n'
        "OBSERVATION: 1. Luigi's Trattoria — luigistrattoria.com — 4.8 stars\n"
        "2. Bella Napoli — bellanapoli.com — 4.6 stars\n"
        "3. Casa Roma — casaroma.net — 4.5 stars\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- got restaurant names with ratings and URLs.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact to open the top-rated result. (Risk: Low)\n"
        "Option B: system_control to open URL in default browser. (Risk: Low)\n"
        "Selection: Option A --- browser_interact gives direct URL control.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Browser opens luigistrattoria.com successfully.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "open", "url": "https://luigistrattoria.com"}'),

    # 1497: Simple system query
    _tc(1497, "What time is it?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- current time is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Date. (Risk: Low, Time: Instant)\n"
        "Option B: clock tool. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- Get-Date gives precise formatted output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current time in HH:mm:ss format.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Date -Format \'HH:mm:ss\'"}'),

    # 1498: Computation with high parametric confidence
    _tc(1498, "Calculate 2^100",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- mathematical constant, but exact value needs computation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with Python. (Risk: Zero, Time: Fast)\n"
        "Option B: calculator tool. (Risk: Zero, Time: Fast)\n"
        "Selection: Option A --- Python handles arbitrary precision natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 1267650600228229401496703205376.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "result = 2**100\\nprint(result)"}'),

    # 1499: Multi-step with Error Delta --- read then process
    _tc(1499, "Read my notes.txt and count the words",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file content is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read then code_execute to count. (Risk: Low, Time: Fast)\n"
        "Option B: shell with PowerShell word count. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- file_read gives raw content, code_execute counts precisely.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: file_read returns text content of notes.txt.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "notes.txt"}\n'
        "OBSERVATION: Meeting at 3pm with design team. Review mockups for dashboard v2. Send feedback to Sarah by EOD Friday. Check deployment logs.\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- got text content.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute to split and count words. (Risk: Zero)\n"
        "Selection: Option A --- straightforward word count.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Word count returns approximately 20 words.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "text = \\"Meeting at 3pm with design team. Review mockups for dashboard v2. Send feedback to Sarah by EOD Friday. Check deployment logs.\\"\\nprint(len(text.split()))"}'),

    # 1500: Reasoning-only (no tool needed)
    _reason(1500, "What is the capital of France?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- established geographical fact\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: None)\n"
        "Option B: web_search to verify. (Risk: None, unnecessary for stable fact)\n"
        "Selection: Option A --- capital cities are stable, well-known facts.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: The capital of France is Paris."),

    # 1501: App launch --- high confidence, simple action
    _tc(1501, "Open Discord",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Discord is a known application\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Discord. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process discord. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Discord application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Discord"}'),

    # 1502: Multi-step search + download with Error Delta
    _tc(1502, "Find the latest Python release and download it",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- know Python releases exist but need current version\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for latest release then browser_interact to open. (Risk: Low)\n"
        "Option B: web_fetch python.org directly. (Risk: Medium, page structure may vary)\n"
        "Selection: Option A --- search finds current version and download link.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: web_search returns Python version number and download URL.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "latest Python release download", "max_results": 3}\n'
        "OBSERVATION: 1. Python 3.13.2 — python.org/downloads — Released Feb 2025\n"
        "2. Python Release Python 3.13.2 | Python.org\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- found Python 3.13.2 with download URL.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact to open download page. (Risk: Low)\n"
        "Selection: Option A --- direct navigation to official download page.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Browser opens Python downloads page.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "open", "url": "https://www.python.org/downloads/"}'),

    # ── Never-prose-tools (1503-1510) ──────────────────────────────

    # 1503: Correct — uses ACTION not prose for search
    _tc(1503, "Look up how to make sourdough bread",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- know general recipe but user wants detailed steps\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for detailed sourdough recipe. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, may miss nuances)\n"
        "Selection: Option A --- web_search provides detailed, verified recipes.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 sourdough recipe results with step-by-step instructions.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "how to make sourdough bread recipe", "max_results": 5}'),

    # 1504: Correct — ANSWER for knowledge, not fake tool call
    _reason(1504, "What does CPU stand for?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- foundational computer science terminology\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: None)\n"
        "Option B: web_search. (Risk: None, unnecessary for stable terminology)\n"
        "Selection: Option A --- CPU is well-established terminology.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: CPU stands for Central Processing Unit. It's the primary component of a computer that performs instructions — arithmetic, logic, control, and I/O operations specified by programs."),

    # 1505: Correct — direct tool use, no "let me" preamble
    _tc(1505, "Check my disk space",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk usage is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-PSDrive for filesystem summary. (Risk: Low, Time: Fast)\n"
        "Option B: system_map query_type=storage. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Get-PSDrive gives precise free/used GB per drive.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns table with drive names, UsedGB, and FreeGB columns.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PSDrive -PSProvider FileSystem | Select-Object Name, @{N=\'Used(GB)\';E={[math]::Round($_.Used/1GB,2)}}, @{N=\'Free(GB)\';E={[math]::Round($_.Free/1GB,2)}}"}'),

    # 1506: Correct — tool for computation, not prose math
    _tc(1506, "What's 15% tip on $87.50?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- simple arithmetic but tool ensures precision\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute for precise calculation. (Risk: Zero, Time: Fast)\n"
        "Option B: calculator tool. (Risk: Zero, Time: Fast)\n"
        "Selection: Option A --- code_execute formats output nicely.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns tip=$13.12, total=$100.62.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "bill = 87.50\\ntip = bill * 0.15\\ntotal = bill + tip\\nprint(f\'Tip: ${tip:.2f}, Total: ${total:.2f}\')"}'),

    # 1507: Correct — uses system_control not prose description
    _tc(1507, "Kill Chrome, it's frozen",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- process killing is a standard system operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control kill chrome. (Risk: Low, Time: Fast)\n"
        "Option B: shell taskkill command. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for process management.\n\n"
        "[INTEGRITY CHECK]\n"
        "Killing Chrome will close all tabs and unsaved work. User explicitly requested this.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Chrome process terminated successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "kill", "target": "chrome"}'),

    # 1508: Correct — ANSWER for opinion, not unnecessary tool
    _reason(1508, "Should I learn Rust or Go?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- well-covered comparison in training data\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge with structured comparison. (Risk: Low)\n"
        "Option B: web_search for latest language benchmarks. (Risk: Low, unnecessary for high-level advice)\n"
        "Selection: Option A --- language trade-offs are stable knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: It depends on your goals:\n\n"
        "**Rust** — Choose if you want systems programming, maximum performance, memory safety without GC, or work on embedded/OS/game engines. Steeper learning curve but deeply rewarding.\n\n"
        "**Go** — Choose if you want fast development, excellent concurrency (goroutines), cloud/DevOps tooling, or microservices. Simpler syntax, faster to become productive.\n\n"
        "If you're already comfortable with C/C++, Rust is a natural step. If you want to build web services and CLI tools quickly, Go is the pragmatic choice."),

    # 1509: Correct — uses web_search for current info, not stale knowledge
    _tc(1509, "Who won the Super Bowl this year?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- sports results are time-sensitive\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for 2025 Super Bowl results. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, may be outdated)\n"
        "Selection: Option A --- current sports results require live data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Super Bowl 2025 winner and score.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Super Bowl 2025 winner", "max_results": 3}'),

    # 1510: Multi-step without prose between steps
    _tc(1510, "Save my clipboard to a file called saved.txt",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- clipboard content is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clipboard paste to get content, then file_write. (Risk: Low)\n"
        "Option B: shell PowerShell Get-Clipboard then redirect. (Risk: Low)\n"
        "Selection: Option A --- clipboard tool is purpose-built for this.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: clipboard returns current clipboard text content.\n\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "paste"}\n'
        "OBSERVATION: Meeting notes from 2025-03-01: Q1 targets revised upward by 12%.\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- got clipboard text.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write to save content. (Risk: Low)\n"
        "Selection: Option A --- direct file write with retrieved content.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File saved.txt created with clipboard content.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "saved.txt", "content": "Meeting notes from 2025-03-01: Q1 targets revised upward by 12%."}'),

    # ── Correct tool selection (1511-1518) ─────────────────────────

    # 1511: shell for system commands, not code_execute
    _tc(1511, "List all running services",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- running services are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Service. (Risk: Low, Time: Fast)\n"
        "Option B: system_map query_type=services. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Get-Service gives detailed service listing with filtering.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns table of running services with Name and DisplayName.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Service | Where-Object {$_.Status -eq 'Running'} | Select-Object Name, DisplayName | Format-Table -AutoSize\"}"),

    # 1512: code_execute for computation, not shell
    _tc(1512, "Generate 10 random passwords",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- password generation algorithm is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with Python secrets module. (Risk: Zero, Time: Fast)\n"
        "Option B: shell with PowerShell random generation. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Python secrets module is cryptographically secure.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 10 random 16-character passwords with mixed characters.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import secrets, string\\nchars = string.ascii_letters + string.digits + string.punctuation\\nfor i in range(10):\\n    pw = ''.join(secrets.choice(chars) for _ in range(16))\\n    print(f'{i+1}. {pw}')\"}"),

    # 1513: file_read for reading files, not shell cat
    _tc(1513, "Show me what's in config.yaml",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file content is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read for config.yaml. (Risk: Low, Time: Fast)\n"
        "Option B: shell with cat/Get-Content. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- file_read is purpose-built for reading files.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns YAML configuration content.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "config.yaml"}'),

    # 1514: system_control for app launch, not shell
    _tc(1514, "Open Notepad",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- Notepad is a standard Windows application\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Notepad. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process notepad. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Notepad application opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Notepad"}'),

    # 1515: web_search for current events, not stale ANSWER
    _tc(1515, "What's the latest news about SpaceX?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- news is real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for latest SpaceX news. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, outdated)\n"
        "Selection: Option A --- current news requires live data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 recent SpaceX headlines.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "SpaceX latest news today", "max_results": 5}'),

    # 1516: academic_search for papers, not web_search
    _tc(1516, "Find research papers on RLHF",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- know key RLHF papers but user wants comprehensive results\n"
        "TEMPORAL VARIANCE: MEDIUM\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: academic_search on Semantic Scholar. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for RLHF papers. (Risk: Low, less focused)\n"
        "Selection: Option A --- academic_search is purpose-built for research paper queries.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns academic papers on RLHF with titles, authors, and abstracts.\n\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "reinforcement learning from human feedback RLHF", "source": "semantic_scholar"}'),

    # 1517: memory_search for personal recall, not web_search
    _tc(1517, "What was that recipe I saved last week?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- user-specific stored data, not in training weights\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: memory_search for saved recipe. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for recipes. (Risk: High, wrong --- user wants their saved data)\n"
        "Selection: Option A --- memory_search queries the user's stored memories.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns previously saved recipe from memory store.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "recipe saved last week"}'),

    # 1518: dns_intel for domain safety, not web_search
    _tc(1518, "Is freesoftware-download.xyz safe?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- .xyz TLD with generic name is suspicious but need verification\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: dns_intel for domain threat analysis. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for domain reputation. (Risk: Low, less precise)\n"
        "Selection: Option A --- dns_intel provides direct threat scoring and domain intelligence.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: dns_intel returns domain age, registrar, threat score, and reputation data.\n\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"target": "freesoftware-download.xyz", "check_type": "full"}'),

    # ── ANSWER vs tool routing (1519-1524) ─────────────────────────

    # 1519: ANSWER for greeting — no tool needed
    _reason(1519, "Hey, how are you?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- greeting is conversational, no factual lookup needed\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer with a friendly greeting. (Risk: None)\n"
        "Option B: Use system_map to report actual system health. (Risk: None, over-engineering)\n"
        "Selection: Option A --- social greeting, not a system health request.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: I'm running smoothly! All systems are operational. What can I help you with?"),

    # 1520: ANSWER for math that's trivially known
    _reason(1520, "What's 2 + 2?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 1.0 --- trivial arithmetic\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly. (Risk: None)\n"
        "Option B: Use calculator tool. (Risk: None, unnecessary overhead)\n"
        "Selection: Option A --- trivially known.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: 4."),

    # 1521: Tool for math that's non-trivial
    _tc(1521, "What's the 50th Fibonacci number?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- large Fibonacci numbers require computation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with iterative Fibonacci. (Risk: Zero, Time: Fast)\n"
        "Option B: calculator with formula. (Risk: Medium, may lose precision)\n"
        "Selection: Option A --- Python handles arbitrary precision integers.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns the 50th Fibonacci number (12586269025).\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "a, b = 0, 1\\nfor _ in range(49):\\n    a, b = b, a + b\\nprint(f\'The 50th Fibonacci number is {b}\')"}'),

    # 1522: ANSWER for well-known factual knowledge
    _reason(1522, "How many planets are in the solar system?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- established astronomical fact\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: None)\n"
        "Option B: web_search. (Risk: None, unnecessary)\n"
        "Selection: Option A --- solar system composition is stable, well-established knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: There are 8 planets in our solar system: Mercury, Venus, Earth, Mars, Jupiter, Saturn, Uranus, and Neptune. Pluto was reclassified as a dwarf planet in 2006."),

    # 1523: Tool for something that needs live data
    _tc(1523, "How many stars does the PyTorch repo have?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- GitHub star counts change continuously\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current PyTorch GitHub stars. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch the GitHub API. (Risk: Medium, needs auth/rate limits)\n"
        "Selection: Option A --- search provides current count without API complexity.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns PyTorch star count from recent search results.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "PyTorch GitHub repository stars 2025", "max_results": 3}'),

    # 1524: ANSWER for subjective/opinion questions
    _reason(1524, "What's the best programming language?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- programming language trade-offs are well-covered in training\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Structured comparison by use case. (Risk: Low)\n"
        "Option B: Pick one and argue for it. (Risk: Medium, less helpful)\n"
        "Selection: Option A --- use-case-based comparison is most actionable.\n\n"
        "[INTEGRITY CHECK]\n"
        "The question assumes one language is \"best\" --- this is a flawed premise. Different languages excel in different domains.\n\n"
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
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- know Rust docs exist at doc.rust-lang.org but should verify\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for official URL then browser_interact to open. (Risk: Low)\n"
        "Option B: browser_interact directly to doc.rust-lang.org. (Risk: Low, but URL might be wrong)\n"
        "Selection: Option A --- SEARCH before OPEN, verify URL first.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: web_search returns official Rust documentation URL.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Rust programming language official documentation", "max_results": 3}\n'
        "OBSERVATION: 1. The Rust Programming Language — doc.rust-lang.org/book\n"
        "2. Rust By Example — doc.rust-lang.org/rust-by-example\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- got official Rust doc URL.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact to open the main book. (Risk: Low)\n"
        "Selection: Option A --- The Rust Programming Language is the primary resource.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Browser opens doc.rust-lang.org/book.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "open", "url": "https://doc.rust-lang.org/book/"}'),

    # 1526: READ before WRITE — understand before modifying
    _tc(1526, "Add a new entry to my todo.txt",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file content is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read first to see current contents, then file_write with appended entry. (Risk: Low)\n"
        "Option B: file_write directly. (Risk: High, may overwrite existing entries)\n"
        "Selection: Option A --- READ before WRITE, must see current contents first.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: file_read returns current todo list entries.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "todo.txt"}\n'
        "OBSERVATION: 1. Buy groceries\n2. Call dentist\n3. Review PR #42\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- got 3 existing todo items.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with existing entries plus new entry #4. (Risk: Low)\n"
        "Selection: Option A --- append new entry while preserving existing ones.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File updated with 4 entries.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "todo.txt", "content": "1. Buy groceries\\n2. Call dentist\\n3. Review PR #42\\n4. New entry (added by Titan)"}'),

    # 1527: FOCUS before INTERACT — bring window forward first
    _tc(1527, "Click the Save button in Notepad",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- standard Windows UI interaction pattern\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: window_control focus Notepad, then screen_interact Ctrl+S. (Risk: Low)\n"
        "Option B: screen_interact directly. (Risk: Medium, window may not be in front)\n"
        "Selection: Option A --- FOCUS before INTERACT, ensure Notepad is in foreground.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: window_control brings Notepad to foreground.\n\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "focus", "window_name": "Notepad"}\n'
        "OBSERVATION: Focused window: Notepad - Untitled\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- Notepad is now focused.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_interact with Ctrl+S hotkey. (Risk: Low, standard save shortcut)\n"
        "Selection: Option A --- keyboard shortcut is more reliable than clicking the button.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Save dialog appears or file saves silently.\n\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "hotkey", "key": "ctrl+s"}'),

    # 1528: FIND before USE — locate file before operating
    _tc(1528, "Run the test script in my project",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- project structure is unknown, need to locate test files\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to find test files, then shell to run pytest. (Risk: Low)\n"
        "Option B: shell to run pytest directly in current dir. (Risk: Medium, may not find tests)\n"
        "Selection: Option A --- FIND before USE, locate test files first.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of test*.py files with full paths.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem -Recurse -Filter \'test*.py\' | Select-Object FullName"}\n'
        "OBSERVATION: C:\\Users\\treyd\\project\\tests\\test_main.py\nC:\\Users\\treyd\\project\\tests\\test_utils.py\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- found test files in tests/ directory.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to run pytest on the tests directory. (Risk: Low)\n"
        "Selection: Option A --- pytest will discover and run all test files.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: pytest runs both test files and reports results.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\project && python -m pytest tests/ -v"}'),

    # 1529: CHECK before DELETE — verify before destructive action
    _tc(1529, "Delete all .tmp files in my Downloads folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to list .tmp files first, then shell to delete. (Risk: Low)\n"
        "Option B: shell to delete directly. (Risk: Medium, blind deletion)\n"
        "Selection: Option A --- CHECK before DELETE, verify what will be removed.\n\n"
        "[INTEGRITY CHECK]\n"
        "Destructive operation --- must verify files before deletion.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of .tmp files with sizes and dates.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem ~/Downloads -Filter \'*.tmp\' | Select-Object Name, Length, LastWriteTime"}\n'
        "OBSERVATION: temp_data.tmp    1.2MB    2025-02-15\ncache_old.tmp    340KB    2025-01-20\nsession.tmp      56KB    2025-03-01\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- found 3 .tmp files totaling ~1.6MB.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Remove-Item to delete all .tmp files. (Risk: Low, verified safe)\n"
        "Selection: Option A --- files are temp/cache, safe to delete.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: All 3 .tmp files deleted successfully.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Remove-Item ~/Downloads/*.tmp -Verbose"}'),

    # 1530: VERIFY after ACTION — confirm the result
    _tc(1530, "Create a folder called projects on my desktop",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- directory creation is a standard operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell New-Item to create, then shell Test-Path to verify. (Risk: Low)\n"
        "Option B: shell mkdir. (Risk: Low)\n"
        "Selection: Option A --- create and verify in two steps.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Directory created at ~/Desktop/projects.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -ItemType Directory -Path ~/Desktop/projects -Force"}\n'
        "OBSERVATION: Directory: C:\\Users\\treyd\\Desktop\nMode: d-----  Name: projects\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- directory created.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Test-Path to verify existence. (Risk: Low)\n"
        "Selection: Option A --- VERIFY after ACTION.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Test-Path returns True.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-Path ~/Desktop/projects"}'),

    # ── Role boundaries (1531-1534) ────────────────────────────────

    # 1531: Tool-calling role stays in tool format, doesn't narrate
    _tc(1531, "What processes are using the most memory?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- process memory usage is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Process sorted by memory. (Risk: Low, Time: Fast)\n"
        "Option B: system_map query_type=processes. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Get-Process gives precise memory values with sorting.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 10 processes sorted by memory usage.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 10 Name, @{N=\'Memory(MB)\';E={[math]::Round($_.WorkingSet64/1MB,1)}}, Id | Format-Table -AutoSize"}'),

    # 1532: Reasoning role gives direct ANSWER for knowledge questions
    _reason(1532, "Explain the difference between TCP and UDP",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- foundational networking concepts\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Structured comparison from parametric knowledge. (Risk: None)\n"
        "Option B: web_search for protocol comparison. (Risk: None, unnecessary)\n"
        "Selection: Option A --- TCP vs UDP is stable, well-established knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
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
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- can generate creative content and write to file\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with generated haiku. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute to generate then file_write. (Risk: Low, unnecessary extra step)\n"
        "Selection: Option A --- direct file_write with haiku content.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File poem.txt created with haiku content.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "poem.txt", "content": "Syntax error found\\nDebugging through the midnight\\nSemicolon missed"}'),

    # 1534: Multi-step with ANSWER at the end (not mid-chain)
    _tc(1534, "How much free space do I have on C: drive?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk usage is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-PSDrive for C: drive stats. (Risk: Low, Time: Fast)\n"
        "Option B: system_map query_type=storage. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Get-PSDrive gives exact free/used values.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns FreeGB and UsedGB for the C: drive.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PSDrive C | Select-Object @{N=\'Free(GB)\';E={[math]::Round($_.Free/1GB,2)}}, @{N=\'Used(GB)\';E={[math]::Round($_.Used/1GB,2)}}"}\n'
        "OBSERVATION: Free(GB): 245.31  Used(GB): 231.69\n"
        "ANSWER: You have **245.31 GB free** on your C: drive (231.69 GB used out of ~477 GB total)."),
]
