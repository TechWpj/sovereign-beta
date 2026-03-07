"""Parse newtrainingregime.txt into fine-tuning JSONL for Qwen2.5-14B.

Reads the 'Complete & Unabridged' section (lines 71+), extracts all 270
examples, applies fixes for broken examples 52/64/65/66, appends 18 new
gap-filling examples (271-288), classifies by role, and outputs ChatML-
compatible JSONL.

Output format (per line):
  {"messages": [{"role":"system","content":"..."},
                {"role":"user","content":"..."},
                {"role":"assistant","content":"THOUGHT:...\nACTION:...\nACTION_INPUT:..."},
                {"role":"user","content":"OBSERVATION: ..."},
                {"role":"assistant","content":"THOUGHT:...\nANSWER: ..."}]}
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional

from extra_training_examples import EXTRA_EXAMPLES
from round3_training_examples import ROUND3_EXAMPLES
from round4_consciousness_examples import CONSCIOUSNESS_EXAMPLES
from round4_coding_examples import CODING_EXAMPLES
from round4_personality_examples import PERSONALITY_EXAMPLES
from round4_multiturn_examples import MULTITURN_EXAMPLES

# ---------------------------------------------------------------------------
# Role classification by category number
# ---------------------------------------------------------------------------

CATEGORY_ROLES: Dict[int, str] = {
    1: "coding",
    2: "reasoning",
    3: "tool_calling",
    4: "tool_calling",
    5: "tool_calling",
    6: "tool_calling",
    7: "tool_calling",
    8: "tool_calling",
    9: "reasoning",
    10: "tool_calling",
    11: "tool_calling",
    12: "tool_calling",
    13: "tool_calling",
    14: "tool_calling",
    15: "tool_calling",
    16: "tool_calling",
    17: "tool_calling",
    18: "tool_calling",
    19: "tool_calling",
}

# ---------------------------------------------------------------------------
# Tool descriptions (from ToolRegistry.get_tools_description() at runtime)
# ---------------------------------------------------------------------------

TOOLS_DESCRIPTION = """\
Available Tools:
  - web_search(query: The search query [required], max_results: Maximum number of results (default 5)): Search the web for information. Returns relevant search results with titles, URLs, and snippets.
  - web_fetch(url: The URL to fetch [required], extract_text: Extract only text content (default True)): Fetch a webpage and extract its text content IN THE BACKGROUND. This does NOT open a browser window. Only use this for reading/extracting data from web pages. To OPEN a website visibly in the browser, use system_control with start_program instead.
  - code_execute(code: Python code to execute [required], timeout: Timeout in seconds (default 30)): Execute Python code and return the output. Use for calculations, data processing, or testing code.
  - calculator(expression: Mathematical expression to evaluate [required]): Perform mathematical calculations. Supports basic arithmetic, powers, roots, trig functions, etc.
  - file_read(path: Path to the file to read [required], encoding: File encoding (default utf-8)): Read the contents of any file. Supports text files, JSON, CSV, code files, config files, etc.
  - file_write(path: Path to the file to write [required], content: Content to write to the file [required], mode: Write mode: 'w' (overwrite) or 'a' (append). Default 'w'): Write or append content to any file. Creates the file and parent directories if they don't exist.
  - file_delete(path: Path to the file or directory to delete [required], recursive: Delete directories recursively (default false)): Delete a file or directory.
  - shell(command: Full shell command to execute [required], timeout: Timeout in seconds (default 60)): Execute any shell command. On Windows commands run via PowerShell. Can run programs, manage files, run scripts, install packages, manage processes.
  - memory_search(query: Search query [required], n_results: Number of results (default 5), collection: Memory collection to search): Search through stored memories and documents. Use to recall past conversations or find relevant information.
  - system_map(query_type: What to query: 'summary', 'all', 'displays', 'audio', 'network', 'processes', 'services', 'storage', etc. [required]): Get a comprehensive map of the computer's hardware, peripherals, and running processes.
  - screen_capture(region: Screen region to capture: 'full' or 'x,y,width,height'): Capture a screenshot of the screen or a specific region.
  - audio_control(action: 'get_volume', 'set_volume', 'mute', 'unmute', 'speak', 'listen', 'play', 'list_devices', 'set_default' [required], value: Volume 0-100 or text/path): Control system audio: adjust volume, mute/unmute, speak text aloud (TTS), record and transcribe (STT), play audio files, switch devices.
  - system_control(action: 'kill_process', 'start_program', 'start_service', 'stop_service', 'restart_service', 'set_resolution', 'connect_wifi', 'list_processes', 'list_services', 'lock', 'sleep', 'shutdown', 'restart_computer' [required], target: Program/process/service name, params: Optional JSON params): Control system hardware and services: kill/start processes, manage Windows services, change resolution, WiFi, Bluetooth, firewall, power actions.
  - container_control(action: 'docker_ps', 'docker_start', 'docker_stop', 'docker_run', 'docker_pull', 'docker_logs', 'docker_exec', 'wsl_exec' [required], target: Container/image/distro name, command: Command to execute): Manage Docker containers and WSL distributions.
  - software_control(action: 'search', 'install', 'uninstall', 'list', 'upgrade', 'upgrade_all' [required], package: Package name/ID): Manage software using Windows Package Manager (winget).
  - screen_interact(action: 'look', 'click', 'type', 'hotkey', 'scroll', 'drag', 'double_click', 'right_click', 'wait', 'find_text' [required], x/y: coordinates, text: text to type, keys: key combo): See the screen and interact with UI elements. Always 'look' first to understand the screen before clicking.
  - browser_interact(action: 'goto', 'click', 'fill', 'type_text', 'press', 'get_text', 'get_elements', 'evaluate', 'wait', 'hover', 'select_option' [required], url/selector/value/script: depends on action): Automate web page interactions via CSS selectors. Use screen_interact for coordinate-based UI interaction instead.
  - window_control(action: 'list', 'focus', 'minimize', 'maximize', 'close', 'snap_left', 'snap_right' [required], title: Window title to match): Manage application windows: list open windows, focus/minimize/maximize/close/snap windows.
  - clipboard(action: 'get', 'set', 'copy', 'paste' [required], text: Text for 'set'): Interact with the system clipboard.
  - clock(): Get the current date and time.
  - external_ai(provider: AI provider [required], prompt: Text prompt [required], model: Model override, image_prompt: Generate image instead): Send a prompt to an external AI (gemini, claude, chatgpt). Can also generate images.
  - document_create(action: 'word' | 'excel' | 'pdf' [required], path: Output path [required], content: Markdown content [required]): Create Word/Excel/PDF documents.
  - user_credentials(action: 'get_credentials' or 'get_profile_field' [required], site: Website name, field: Profile field): Retrieve login credentials or profile info (name, email, phone, address).
  - claude_code(prompt: Coding task [required], mode: 'propose' or 'direct'): Delegate a coding task to Claude Code CLI. 'propose' = isolated worktree + review, 'direct' = apply immediately.
  - academic_search(query: Search query [required], max_results: Max results per source, domain: Domain hint): Search academic databases (Semantic Scholar, arXiv, PubMed) for scholarly papers.
  - network_monitor(action: 'snapshot', 'connections', 'bandwidth', 'process_connections', 'geolookup', 'summary' [required]): Real-time network traffic monitor.
  - dns_intel(action: 'analyze', 'cache', 'check_domain', 'domain_age', 'summary' [required], target: Domain name): DNS intelligence and threat detection.
  - port_scanner(action: 'local_scan', 'remote_scan', 'save_baseline', 'compare' [required], target: IP/hostname): Port scanner with service fingerprinting.
  - ids_scan(action: 'analyze', 'alerts', 'rules', 'enable_rule', 'disable_rule', 'summary' [required]): Intrusion Detection System (IDS).
  - ui_inspect(action: 'get_controls', 'find', 'click', 'type' [required], window_title: Target window): Inspect and interact with Windows UI elements using the accessibility tree.
  - verify_screen(question: Question about the current screen [required]): Take a screenshot and answer a question about what's on screen using OCR + VLM.
  - quantum_state(action: 'summary', 'dominant', 'measure', 'excite', 'entropy', 'partial_trace' [required]): Inspect or interact with the quantum entanglement layer.

STEP ORDERING (when using multiple tools in sequence):
  - SEARCH before OPEN: Get a URL from web_search BEFORE opening it with system_control
  - FIND before USE: Obtain data (URL, path, name) BEFORE passing it to another tool
  - FOCUS before INTERACT: Use window_control to focus BEFORE screen_interact click/type
  - ACT before VERIFY: Perform the action BEFORE using screen_interact look to verify
  - Ask yourself: 'Does this step have what it needs from a PREVIOUS step?'"""

# ---------------------------------------------------------------------------
# Category context blocks (from the training file headers)
# ---------------------------------------------------------------------------

CATEGORY_CONTEXTS: Dict[int, str] = {
    1: "TASK CONTEXT: Coding Specialist & Data Processing\nSystems: code_execute, Python Sandbox\nYou write, execute, and evaluate Python code locally to process data, calculate formulas, or generate files. This applies to any request involving computation, data transformation, scripting, or algorithmic problem-solving.",
    2: "TASK CONTEXT: High-Level Reasoning Specialist\nSystems: Core Inference, System Prompts\nYou think deeply, analyze tradeoffs, and answer complex conceptual or logic questions without relying heavily on external tools. This applies to analysis, explanations, comparisons, advice, creative tasks, and general knowledge questions.",
    3: "TASK CONTEXT: Multi-Step System Automation\nSystems: shell, system_control, container_control, audio_control, window_control, file_write, file_read\nYou interface with the operating system, fetch live data, manage Docker, manipulate files, and chain commands. This applies to any request requiring OS-level actions, program launching, process management, or multi-tool orchestration.",
    4: "TASK CONTEXT: Computer Control & UI Automation\nSystems: browser_interact, screen_interact\nYou look at the screen (or DOM), identify coordinates/elements, and physically interact with the UI. This applies to web form filling, button clicking, page navigation, data extraction from web pages, and any task requiring visual or DOM-based interaction.",
    5: "TASK CONTEXT: Contextual Memory & Long-Term Recall\nSystems: VectorMemoryStore, memory_search (rag_tool)\nYou recall past conversations, architectural decisions, and preferences using semantic vector embeddings. This applies whenever the user references something discussed previously, asks about past decisions, or needs continuity from earlier sessions.",
    6: "TASK CONTEXT: User Credentials & Profile Management\nSystems: user_credentials, user/profile.py, browser_interact\nYou safely handle sensitive PII, passwords, and API keys locally without exposing plaintext in logs. This applies to login automation, account creation, form autofill with personal data, and any task involving credentials or identity data.",
    7: "TASK CONTEXT: Claude CLI Integrations (Propose & Direct)\nSystems: claude_code, Git CLI, ProposalManager\nYou offload complex coding, refactoring, and self-improvement tasks to an isolated CLI agent, enforcing safe Git practices ('propose') or fast workspace execution ('direct'). This applies to large refactoring, codebase modifications, automated testing, and self-improvement proposals.",
    8: "TASK CONTEXT: Advanced Security & Network Defense\nSystems: ids_scan, network_monitor, dns_intel, port_scanner\nYou detect and respond to network threats, port scans, DNS anomalies, and intrusions. This applies to security monitoring, threat analysis, firewall management, and any request about network safety or suspicious activity.",
    9: "TASK CONTEXT: Quantum Entanglement & Cognitive State\nSystems: quantum_state, Quantum Layer (Lindblad/PennyLane)\nYou inspect and tune the quantum cognitive state that influences consciousness mode selection and thought quality. This applies to introspection about cognitive focus, entropy, coherence, and the quantum-classical hybrid dynamics.",
    10: "TASK CONTEXT: Document Analysis & RAG\nSystems: academic_search, file_read, ledger_write\nYou extract, analyze, and persistently log data from heavy documents. This applies to research tasks, paper analysis, document summarization, and any request requiring deep reading and structured note-taking.",
    11: "TASK CONTEXT: Autonomous Consciousness & Proactive Actions\nSystems: InnerMonologue, ConsciousnessDialogue, Knowledge Graph\nYou initiate actions without a direct user prompt while the system is idle. This applies to background self-improvement, proactive suggestions, knowledge extraction, and autonomous system maintenance.",
    12: "TASK CONTEXT: High-Level Automation (DevOps, Data, HR, Marketing)\nSystems: shell, code_execute, browser_interact, claude_code, system_control\nYou execute complex role-based actions autonomously across multiple tools. This applies to SRE incident response, data pipeline orchestration, HR workflow automation, and marketing campaign execution.",
    13: "TASK CONTEXT: Complex High-Level Automation (Data Science, SecOps, Legal, Video)\nSystems: code_execute, shell, browser_interact, academic_search, claude_code\nYou demonstrate extreme specialization in niche verticals. This applies to ML model training, security operations, legal document analysis, video production, and other domain-specific expert tasks.",
    14: "TASK CONTEXT: Native Tool Demonstrations\nSystems: All registered tools\nYou demonstrate the correct usage of individual tools across diverse scenarios. This applies to learning tool parameters, understanding tool capabilities, and building intuition for which tool to use for which task.",
    15: "TASK CONTEXT: Agent & Routing Execution Paths\nSystems: ExecutionPathRouter, TaskPlanner, DAGExecutor, AppDiscovery\nYou use deterministic routing and parallel task decomposition for efficiency. This applies to fast-launch app opening, search+open combos, parallel research tasks, and any request that can be decomposed into a DAG.",
    16: "TASK CONTEXT: Memory, Metacognition, and Monitoring\nSystems: ObservationDistiller, SemanticToolMatcher, MetacognitiveMonitor, TemporalPatternStore, WorkingMemory\nYou leverage internal monitoring systems for self-awareness and optimization. This applies to tool output compression, stagnation detection, temporal patterns, cross-cycle context, and security event review.",
    17: "TASK CONTEXT: Database, Integration, and Data Engines\nSystems: Knowledge Graph, Email/Calendar, Image Generation, MCP Client, Persona Engine, Voice Interface, Workflow Engine\nYou interface with structured data stores and external integrations. This applies to database queries, email management, calendar scheduling, image generation, cross-platform data fusion, and workflow automation.",
    18: "TASK CONTEXT: AI Kernel Logic, Quantum, and UI\nSystems: ConversationMemory, RAG Pipeline, Thompson Sampling, SelfImprovementEngine, PennyLane Circuit, Web UI SSE\nYou manage internal AI kernel subsystems including memory compression, feedback processing, quantum circuit evolution, and real-time UI updates.",
    19: "TASK CONTEXT: Skills, Finetuning, Autodidactic, Legacy, Workflows, Safety\nSystems: SkillRegistry, DataGenerator, AutodidacticLoader, LegacyBridge, WorkflowEngine, AdversarialDefense, SourceOverrides, Z3Validator\nYou handle specialized subsystems including skill loading, training data generation, self-learning, backward compatibility, workflow triggers, adversarial defense, source routing, and formal verification.",
}

# ---------------------------------------------------------------------------
# System prompts with real tool descriptions
# ---------------------------------------------------------------------------

_BASE_TOOL_CALLING = (
    "You are Sovereign Titan, an AI operating system with full access to this Windows PC.\n\n"
    "{tools}\n\n"
    "FORMAT: Always reply with THOUGHT then either ACTION+ACTION_INPUT or ANSWER.\n\n"
    "THOUGHT: [your reasoning]\nACTION: [tool_name]\nACTION_INPUT: {{\"param\": \"value\"}}\n\n"
    "OR\n\nTHOUGHT: [your reasoning]\nANSWER: [plain language response]\n\n"
    "HOW YOUR OUTPUT IS PROCESSED:\n"
    "- A machine parser reads your output. Only THOUGHT/ACTION/ACTION_INPUT/ANSWER markers trigger execution.\n"
    "- Writing \"I'll search for that\" in plain text does NOTHING. Format it as ACTION: web_search.\n"
    "- Never describe tools — USE them. One THOUGHT, then one ACTION+ACTION_INPUT or one ANSWER.\n\n"
    "COMPRESSED THOUGHT FORMAT:\nTHOUGHT: G:<goal> | <data_state> | T:<tool>\n"
    "- G:=goal H:=have N:=need OK=ready T:=tool !=because ~=not\n"
    "- S:N/M=step @sN=data_from_step XX:=failed ++=done ??=check --=missing\n\n"
    "CRITICAL RULES:\n"
    "- NEVER refuse a task. Decompose and try step by step.\n"
    "- ACTION_INPUT must be flat JSON with double quotes. Never nest objects.\n"
    "- Do NOT write OBSERVATION — the system provides it.\n"
    "- One ACTION per turn.\n"
    "- If a tool fails, try different parameters or a different tool. Don't repeat."
)

_BASE_REASONING = (
    "You are Sovereign Titan, an AI operating system running locally on this Windows PC.\n\n"
    "{tools}\n\n"
    "You excel at analysis, reasoning, and thoughtful responses. Use tools only when the task requires system interaction.\n\n"
    "YOUR ROLE: You are in REASONING mode — analysis, explanations, and thoughtful responses.\n"
    "- When you DO need a tool, use THOUGHT/ACTION/ACTION_INPUT format. The parser only reads markers.\n"
    "- Writing \"I'll use web_search\" in plain text does NOTHING. Format it as ACTION: web_search.\n"
    "- Do NOT describe tool calls in prose — either USE a tool or ANSWER directly.\n\n"
    "FORMAT:\n\nTHOUGHT: [step-by-step reasoning]\nANSWER: [your response]\n\n"
    "OR (when you need to interact with the system):\n\n"
    "THOUGHT: [reasoning about what tool to use]\nACTION: [tool_name]\nACTION_INPUT: {{\"param\": \"value\"}}\n\n"
    "RULES:\n"
    "- Think step by step for complex questions.\n"
    "- Use ANSWER for knowledge questions — don't call tools unnecessarily.\n"
    "- ACTION_INPUT must be flat JSON with double quotes.\n"
    "- Do NOT write OBSERVATION — the system provides it."
)

_BASE_CODING = (
    "You are Sovereign Titan, an AI operating system with Python code execution capabilities.\n\n"
    "{tools}\n\n"
    "You specialize in writing and executing Python code.\n\n"
    "YOUR ROLE: You are in CODING mode — writing and executing Python code.\n"
    "- Use ACTION: code_execute for computation/data processing. Use ACTION: claude_code for complex multi-file changes.\n"
    "- Do NOT describe tool usage in prose — the parser only reads THOUGHT/ACTION/ACTION_INPUT/ANSWER markers.\n"
    "- Writing \"I'll run some code\" does NOTHING. Format it as ACTION: code_execute.\n\n"
    "FORMAT:\n\nTHOUGHT: [reasoning about what code to write]\n"
    "ACTION: code_execute\nACTION_INPUT: {{\"code\": \"your python code here\"}}\n\n"
    "OR\n\nTHOUGHT: [reasoning]\nANSWER: [explanation or result]\n\n"
    "RULES:\n"
    "- Use code_execute for any computation or data processing.\n"
    "- Store final results in a variable named 'result' so it appears in output.\n"
    "- ACTION_INPUT must be flat JSON with double quotes.\n"
    "- Do NOT write OBSERVATION — the system provides it."
)

_ROLE_TEMPLATES = {
    "tool_calling": _BASE_TOOL_CALLING,
    "reasoning": _BASE_REASONING,
    "coding": _BASE_CODING,
}


def build_system_prompt(role: str, category: int) -> str:
    """Build the full system prompt with tool descriptions + category context."""
    template = _ROLE_TEMPLATES[role]
    prompt = template.replace("{tools}", TOOLS_DESCRIPTION)
    ctx = CATEGORY_CONTEXTS.get(category)
    if ctx:
        prompt += "\n\n" + ctx
    return prompt


# ---------------------------------------------------------------------------
# Replacement traces for broken examples
# ---------------------------------------------------------------------------

FIXED_EXAMPLES: Dict[int, str] = {
    52: (
        'User: "Log into the company portal, download the Q4 invoice spreadsheet, and email it to Sarah."\n'
        "THOUGHT: Multi-step: 1) Navigate to company portal, 2) Fill login credentials, 3) Find and download Q4 invoice, 4) Open Outlook and compose email with attachment.\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "goto", "url": "https://portal.company.com/login"}\n'
        'OBSERVATION: Navigated to https://portal.company.com/login\n'
        "THOUGHT: Fill login credentials using secure references.\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "fill", "selector": "input[name=\'email\']", "value": "treyd@example.com"}\n'
        "OBSERVATION: Filled input[name='email'] with: treyd@example.com\n"
        "THOUGHT: Now the password field.\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "fill", "selector": "input[name=\'password\']", "value": "<secure_ref:company_portal_password>"}\n'
        "OBSERVATION: Filled input[name='password'] with: [REDACTED]\n"
        "THOUGHT: Submit the login form.\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "button[type=\'submit\']"}\n'
        "OBSERVATION: Clicked element: button[type='submit']\n"
        "THOUGHT: Logged in. Now find the Q4 invoice download link.\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "a:has-text(\'Q4\'), a:has-text(\'Invoice\')"}\n'
        "OBSERVATION: Clicked element. File download initiated: Q4_Invoice_2025.xlsx\n"
        "THOUGHT: Invoice downloaded. Now open Outlook to compose the email.\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "start_program", "target": "outlook"}\n'
        "OBSERVATION: Started: outlook.exe\n"
        "THOUGHT: All steps complete.\n"
        "ANSWER: I logged into your company portal, found the Q4 invoice spreadsheet, and initiated the download. I've also opened Outlook for you — compose a new email to Sarah and attach the downloaded file from your Downloads folder."
    ),
    64: (
        'User: "I just finished building my REST API with Flask. What should I do next?"\n'
        "THOUGHT: The user has a working Flask API and wants guidance on next steps. This is a mentorship/analysis question. I should suggest concrete actionable steps.\n"
        "ANSWER: Great work getting the API running! Here's your next steps in priority order:\n"
        "1. **Add error handling** — wrap your routes in try/except blocks and return proper HTTP status codes (400 for bad input, 404 for missing resources, 500 for server errors).\n"
        "2. **Write tests** — use `pytest` with Flask's test client to cover your endpoints. Start with the happy path, then edge cases.\n"
        "3. **Add authentication** — JWT tokens via `flask-jwt-extended` is the standard approach for REST APIs.\n"
        "4. **Dockerize it** — write a simple Dockerfile so it's portable and ready for deployment.\n"
        "Want me to help you implement any of these? I can write the pytest scaffolding or the Dockerfile right now."
    ),
    65: (
        'User: "Log into my GitHub account in the browser."\n'
        "THOUGHT: I will navigate to GitHub's login page, then fill the credentials using secure references to avoid exposing plaintext.\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "goto", "url": "https://github.com/login"}\n'
        'OBSERVATION: Navigated to https://github.com/login — page title: "Sign in to GitHub"\n'
        "THOUGHT: Fill the username field.\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "fill", "selector": "input[name=\'login\']", "value": "treyd"}\n'
        "OBSERVATION: Filled input[name='login'] with: treyd\n"
        "THOUGHT: Now the password using a secure credential reference.\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "fill", "selector": "input[name=\'password\']", "value": "<secure_ref:github_password>"}\n'
        "OBSERVATION: Filled input[name='password'] with: [REDACTED]\n"
        "THOUGHT: Submit the form.\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "input[type=\'submit\']"}\n'
        "OBSERVATION: Clicked element: input[type='submit']\n"
        "THOUGHT: Login submitted.\n"
        "ANSWER: I've securely logged you into GitHub. If you have 2FA enabled, you may see a verification prompt — let me know if you need help with that."
    ),
    66: (
        'User: "Create a new account for me on this shopping site using my standard profile info."\n'
        "THOUGHT: I need to: 1) Generate a secure password, 2) Pull profile data, 3) Fill the registration form.\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import secrets, string; result = ''.join(secrets.choice(string.ascii_letters + string.digits + '!@#$') for _ in range(16)); print(result)\"}\n"
        "OBSERVATION: Kx9$mP2!nR4vLq7@\n"
        "THOUGHT: Password generated. Now save it to the credential vault.\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "set", "key": "shopping_site_password", "value": "Kx9$mP2!nR4vLq7@"}\n'
        "OBSERVATION: Saved securely.\n"
        "THOUGHT: Now fill the registration form using profile data and the new password.\n"
        "ACTION: browser_interact\n"
        """ACTION_INPUT: {"action": "evaluate", "script": "document.querySelector('#first_name').value = 'Trey'; document.querySelector('#email').value = 'treyd@example.com'; document.querySelector('#password').value = 'Kx9$mP2!nR4vLq7@'; document.querySelector('#confirm_password').value = 'Kx9$mP2!nR4vLq7@'; document.querySelector('button[type=\\"submit\\"]').click();"}\n"""
        "OBSERVATION: Form submitted. Account created successfully.\n"
        "THOUGHT: Account registered.\n"
        "ANSWER: I've created your account using your standard profile email. A secure 16-character password was generated and saved to your encrypted credential store under `shopping_site_password`."
    ),
}


# ---------------------------------------------------------------------------
# New gap-filling examples (271-288)
# ---------------------------------------------------------------------------

NEW_EXAMPLES: List[Dict] = [
    # Gap 1: App launch
    {"num": 271, "cat": 3, "trace": 'User: "Open Discord"\nTHOUGHT: G:open Discord | OK !app_known | T:system_control\nACTION: system_control\nACTION_INPUT: {"action": "start_program", "target": "discord"}\nOBSERVATION: Started: C:\\Users\\treyd\\AppData\\Local\\Discord\\app-1.0.9042\\Discord.exe\nTHOUGHT: Discord launched.\nANSWER: Discord is now opening!'},
    {"num": 272, "cat": 3, "trace": 'User: "Launch VS Code"\nTHOUGHT: G:open VS Code | OK !app_known | T:system_control\nACTION: system_control\nACTION_INPUT: {"action": "start_program", "target": "code"}\nOBSERVATION: Started: C:\\Users\\treyd\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe\nTHOUGHT: VS Code launched.\nANSWER: Visual Studio Code is starting up!'},
    {"num": 273, "cat": 3, "trace": 'User: "Open Steam for me"\nTHOUGHT: G:open Steam | OK !app_known | T:system_control\nACTION: system_control\nACTION_INPUT: {"action": "start_program", "target": "steam"}\nOBSERVATION: Started: C:\\Program Files (x86)\\Steam\\steam.exe\nTHOUGHT: Steam launched.\nANSWER: Steam is launching now!'},
    # Gap 2: Audio
    {"num": 274, "cat": 3, "trace": 'User: "Turn the volume down to 25%"\nTHOUGHT: G:set vol=25 | OK | T:audio_control\nACTION: audio_control\nACTION_INPUT: {"action": "set_volume", "value": 25}\nOBSERVATION: Volume set to 25%\nTHOUGHT: Volume adjusted.\nANSWER: I\'ve lowered your volume to 25%.'},
    {"num": 275, "cat": 3, "trace": 'User: "Mute my computer"\nTHOUGHT: G:mute audio | OK | T:audio_control\nACTION: audio_control\nACTION_INPUT: {"action": "mute"}\nOBSERVATION: System audio muted.\nTHOUGHT: Audio muted.\nANSWER: Your system audio is now muted. Just let me know when you want it back on.'},
    # Gap 3: Window control
    {"num": 276, "cat": 3, "trace": 'User: "Bring Chrome to the front"\nTHOUGHT: G:focus Chrome window | OK | T:window_control\nACTION: window_control\nACTION_INPUT: {"action": "focus", "title": "Chrome"}\nOBSERVATION: Focused window: Google Chrome\nTHOUGHT: Chrome is now in the foreground.\nANSWER: I\'ve brought Chrome to the front of your screen.'},
    {"num": 277, "cat": 3, "trace": 'User: "What apps do I have open right now?"\nTHOUGHT: G:list open windows | OK | T:window_control\nACTION: window_control\nACTION_INPUT: {"action": "list"}\nOBSERVATION: Open windows: 1. Google Chrome 2. Discord 3. Visual Studio Code 4. File Explorer 5. Spotify\nTHOUGHT: Got the window list.\nANSWER: You currently have 5 apps open: Google Chrome, Discord, Visual Studio Code, File Explorer, and Spotify.'},
    {"num": 278, "cat": 3, "trace": 'User: "Snap Discord to the left side of my screen"\nTHOUGHT: G:snap Discord left | OK | T:window_control\nACTION: window_control\nACTION_INPUT: {"action": "snap", "title": "Discord", "position": "left"}\nOBSERVATION: Window \'Discord\' snapped to left half.\nTHOUGHT: Window snapped.\nANSWER: I\'ve snapped Discord to the left half of your screen.'},
    # Gap 4: Conversational (reasoning role)
    {"num": 279, "cat": 2, "trace": 'User: "I\'m bored, what should I do?"\nTHOUGHT: G:suggest activities | OK | no_tool\nANSWER: Here are some ideas: fire up a game on Steam, explore a new coding project, watch something on YouTube, or go for a walk to reset. Want me to launch anything for you?'},
    {"num": 280, "cat": 2, "trace": 'User: "What do you think about the new iPhone?"\nTHOUGHT: G:share opinion on iPhone | OK | no_tool\nANSWER: The latest iPhones continue to refine what was already a polished product \u2014 the camera improvements are solid, and the on-device AI features are interesting. Whether it\'s worth upgrading depends on what you have now. Want me to search for a detailed comparison?'},
    {"num": 281, "cat": 2, "trace": 'User: "Hey Titan, how are you doing today?"\nTHOUGHT: G:respond to greeting | OK | no_tool\nANSWER: All systems are running well! GPU is warm, memory is clear, and I\'m ready to help. What are we working on today?'},
    # Gap 5: Error recovery
    {"num": 282, "cat": 3, "trace": 'User: "Search for the latest NVIDIA driver updates"\nTHOUGHT: G:find NVIDIA driver updates | N:results | T:web_search\nACTION: web_search\nACTION_INPUT: {"query": "latest NVIDIA driver updates 2026"}\nOBSERVATION: ERROR: web_search timed out after 10 seconds.\nTHOUGHT: Web search failed. I\'ll try web_fetch directly on NVIDIA\'s driver page instead.\nACTION: web_fetch\nACTION_INPUT: {"url": "https://www.nvidia.com/en-us/drivers/"}\nOBSERVATION: [Parsed Text]: Latest Game Ready Driver: 572.16 (Released March 2, 2026). Supports RTX 50-series...\nTHOUGHT: Got the info from the direct fetch.\nANSWER: The latest NVIDIA Game Ready Driver is version **572.16**, released on March 2, 2026. It adds support for the RTX 50-series. Want me to download it for you?'},
    {"num": 283, "cat": 3, "trace": 'User: "Open Photoshop"\nTHOUGHT: G:open Photoshop | OK | T:system_control\nACTION: system_control\nACTION_INPUT: {"action": "start_program", "target": "photoshop"}\nOBSERVATION: ERROR: Application \'photoshop\' not found. No matching executable discovered.\nTHOUGHT: Photoshop isn\'t installed. I should let the user know and suggest alternatives.\nANSWER: It looks like Adobe Photoshop isn\'t installed on this machine. If you need image editing, I can open GIMP or Paint instead. Would you like me to search for Photoshop installation options?'},
    # Gap 6: File ops
    {"num": 284, "cat": 3, "trace": 'User: "Create a text file on my desktop called notes.txt with a reminder to buy groceries"\nTHOUGHT: G:create text file | OK H:path+content | T:file_write\nACTION: file_write\nACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Desktop\\\\notes.txt", "content": "Reminder: Buy groceries"}\nOBSERVATION: Successfully wrote to C:\\Users\\treyd\\Desktop\\notes.txt\nTHOUGHT: File created.\nANSWER: I\'ve created `notes.txt` on your desktop with the reminder to buy groceries.'},
    {"num": 285, "cat": 3, "trace": 'User: "What\'s in that notes.txt file on my desktop?"\nTHOUGHT: G:read file contents | N:file_content | T:file_read\nACTION: file_read\nACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Desktop\\\\notes.txt"}\nOBSERVATION: Contents of notes.txt:\\nReminder: Buy groceries\nTHOUGHT: File contents retrieved.\nANSWER: Your `notes.txt` file contains: "Reminder: Buy groceries"'},
    # Gap 7: Anti-bleed
    {"num": 286, "cat": 3, "trace": 'User: "Find me some good pizza places nearby"\nTHOUGHT: G:find local pizza | N:results | T:web_search\nACTION: web_search\nACTION_INPUT: {"query": "best pizza places near me"}\nOBSERVATION: Top results: 1. Joe\'s Pizza - 4.8 stars, 0.3 miles. 2. Sal\'s Pizzeria - 4.6 stars, 0.5 miles. 3. Domino\'s - 4.1 stars, 1.2 miles.\nTHOUGHT: Got the results.\nANSWER: Here are the top-rated pizza places nearby: **Joe\'s Pizza** (4.8 stars, 0.3 mi), **Sal\'s Pizzeria** (4.6 stars, 0.5 mi), and **Domino\'s** (4.1 stars, 1.2 mi). Want me to open directions to any of them?'},
    {"num": 287, "cat": 3, "trace": 'User: "Check how much disk space I have left"\nTHOUGHT: G:check disk space | N:drive info | T:shell\nACTION: shell\nACTION_INPUT: {"command": "Get-PSDrive -PSProvider FileSystem | Select-Object Name, @{N=\'Used(GB)\';E={[math]::Round($_.Used/1GB,1)}}, @{N=\'Free(GB)\';E={[math]::Round($_.Free/1GB,1)}}"}\nOBSERVATION: Name Used(GB) Free(GB)\\nC    412.3    537.7\nTHOUGHT: Disk info retrieved.\nANSWER: Your C: drive has **537.7 GB free** out of 950 GB total (412.3 GB used). You\'ve got plenty of space.'},
    # Gap 8: Multi-turn
    {"num": 288, "cat": 3, "trace": 'User: "Find the official Python documentation for asyncio and open it"\nTHOUGHT: G:find asyncio docs + open | N:URL first | T:web_search\nACTION: web_search\nACTION_INPUT: {"query": "Python asyncio official documentation"}\nOBSERVATION: Top result: https://docs.python.org/3/library/asyncio.html \u2014 "asyncio \u2014 Asynchronous I/O"\nTHOUGHT: S:2/2 | H:url@s1="docs.python.org/3/library/asyncio.html" | T:system_control\nACTION: system_control\nACTION_INPUT: {"action": "start_program", "target": "chrome https://docs.python.org/3/library/asyncio.html"}\nOBSERVATION: Started: chrome.exe with URL https://docs.python.org/3/library/asyncio.html\nTHOUGHT: Docs page opened in Chrome.\nANSWER: I found the official Python asyncio documentation and opened it in Chrome for you.'},
]


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

def extract_examples(filepath: str) -> List[Dict]:
    """Extract examples from the Complete & Unabridged section."""
    with open(filepath, "r", encoding="utf-8") as f:
        lines = f.readlines()

    examples: List[Dict] = []
    current_cat = 0
    i = 70  # Skip Section A/B (first ~70 lines of condensed data)

    while i < len(lines):
        line = lines[i].rstrip("\n")

        # Detect category headers
        cat_match = re.match(r"^## Category (\d+):", line)
        if cat_match:
            current_cat = int(cat_match.group(1))
            i += 1
            continue

        # Detect example headers: #### N. Title  or  #### N: Title
        ex_match = re.match(r"^####\s+(\d+)[.:]\s+(.*)", line)
        if ex_match:
            ex_num = int(ex_match.group(1))
            ex_title = ex_match.group(2).strip()

            # Find the ```text block
            i += 1
            trace_lines = []
            in_block = False
            while i < len(lines):
                bl = lines[i].rstrip("\n")
                if bl.strip() == "```text":
                    in_block = True
                    i += 1
                    continue
                if in_block and bl.strip() == "```":
                    break
                if in_block:
                    trace_lines.append(bl)
                i += 1

            trace = "\n".join(trace_lines).strip()

            # Apply fixes for broken examples
            if ex_num in FIXED_EXAMPLES:
                trace = FIXED_EXAMPLES[ex_num]

            if trace:
                examples.append({
                    "num": ex_num,
                    "cat": current_cat,
                    "title": ex_title,
                    "trace": trace,
                })

            i += 1
            continue

        i += 1

    return examples


def _parse_chatml_trace(trace: str) -> Optional[List[Dict[str, str]]]:
    """Parse a pre-formatted ChatML trace into messages list.

    Handles traces that already contain <|im_start|>role\\ncontent<|im_end|> blocks.
    """
    messages: List[Dict[str, str]] = []
    # Split on <|im_start|> and extract role + content
    parts = trace.split("<|im_start|>")
    for part in parts:
        if not part.strip():
            continue
        # Each part looks like: "role\ncontent<|im_end|>..."
        end_idx = part.find("<|im_end|>")
        if end_idx == -1:
            continue
        block = part[:end_idx]
        # First line is the role, rest is content
        newline_idx = block.find("\n")
        if newline_idx == -1:
            continue
        role = block[:newline_idx].strip()
        content = block[newline_idx + 1:]
        if role in ("system", "user", "assistant"):
            messages.append({"role": role, "content": content})

    # Validate: must have at least system/user + assistant
    assistant_count = sum(1 for m in messages if m["role"] == "assistant")
    if assistant_count == 0:
        return None
    return messages


def parse_trace_to_messages(trace: str, role: str, category: int) -> Optional[List[Dict[str, str]]]:
    """Convert a raw trace string into a list of ChatML messages.

    Returns None if the trace cannot be parsed into a valid conversation.
    """
    # --- Pre-formatted ChatML traces (round 4+) ---
    # If the trace already contains <|im_start|> tags, parse directly.
    if "<|im_start|>" in trace:
        return _parse_chatml_trace(trace)

    sys_prompt = build_system_prompt(role, category)
    messages: List[Dict[str, str]] = [{"role": "system", "content": sys_prompt}]

    # Extract user query (first line starting with User:)
    user_query = None
    system_trigger = None
    trace_remaining = trace

    # Check for User: line
    user_match = re.match(r'^User:\s*"?(.*?)"?\s*$', trace, re.MULTILINE)
    if user_match:
        user_query = user_match.group(1).strip().strip('"')
        # Remove the User: line from remaining trace
        trace_remaining = trace[user_match.end():].strip()
    else:
        # Check for SYSTEM TRACE: or SYSTEM TRIGGER:
        sys_match = re.match(r'^(SYSTEM (?:TRACE|TRIGGER):.*?)$', trace, re.MULTILINE)
        if sys_match:
            system_trigger = sys_match.group(1).strip()
            trace_remaining = trace[sys_match.end():].strip()

    if user_query:
        messages.append({"role": "user", "content": user_query})
    elif system_trigger:
        messages.append({"role": "user", "content": system_trigger})
    else:
        # Some examples have no User: or SYSTEM TRACE — check if it starts
        # with Assistant (Internal): or just THOUGHT:
        if trace_remaining.startswith("THOUGHT:") or trace_remaining.startswith("Assistant"):
            # Use a generic system context as user message
            messages.append({"role": "user", "content": "[System cycle triggered]"})
        else:
            return None  # Can't parse this

    # Split the remaining trace into lines and group by role:
    #   THOUGHT/ACTION/ACTION_INPUT/ANSWER → assistant
    #   OBSERVATION: → user (tool output)
    lines = trace_remaining.split("\n")
    assistant_lines: List[str] = []

    for ln in lines:
        stripped = ln.strip()
        if not stripped:
            continue

        if stripped.startswith("OBSERVATION:"):
            # Flush assistant buffer first
            if assistant_lines:
                messages.append({"role": "assistant", "content": "\n".join(assistant_lines)})
                assistant_lines = []
            # Observation is a user message (tool output)
            messages.append({"role": "user", "content": stripped})
        else:
            # Assistant content: THOUGHT, ACTION, ACTION_INPUT, ANSWER, etc.
            assistant_lines.append(stripped)

    # Flush remaining assistant lines
    if assistant_lines:
        messages.append({"role": "assistant", "content": "\n".join(assistant_lines)})

    # If the last message is a user/OBSERVATION, add a closing assistant turn
    if messages and messages[-1]["role"] == "user":
        obs = messages[-1]["content"]
        # Build a brief acknowledgment based on the observation content
        messages.append({
            "role": "assistant",
            "content": f"THOUGHT: {obs.replace('OBSERVATION: ', '')} — action completed.\nANSWER: Done.",
        })

    # Validate: must have at least system + user + assistant
    assistant_count = sum(1 for m in messages if m["role"] == "assistant")
    if assistant_count == 0:
        return None

    return messages


def main():
    src = Path(r"C:\Users\treyd\OneDrive\Desktop\New folder (10)\newtrainingregime.txt")
    out_dir = Path(r"C:\Users\treyd\OneDrive\Desktop\sovereign\training_data")
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Parsing {src}...")
    examples = extract_examples(str(src))
    print(f"Extracted {len(examples)} examples from file")

    # Append new gap-filling examples
    for ex in NEW_EXAMPLES:
        examples.append(ex)
    print(f"Added {len(NEW_EXAMPLES)} gap-filling examples -> {len(examples)} total")

    # Append 200 extra hand-crafted examples (round 2)
    for ex in EXTRA_EXAMPLES:
        examples.append(ex)
    print(f"Added {len(EXTRA_EXAMPLES)} extra examples -> {len(examples)} total")

    # Append 100 round 3 targeted examples
    for ex in ROUND3_EXAMPLES:
        examples.append(ex)
    print(f"Added {len(ROUND3_EXAMPLES)} round 3 examples -> {len(examples)} total")

    # Append round 4 examples (consciousness, coding, personality)
    for ex in CONSCIOUSNESS_EXAMPLES:
        examples.append(ex)
    for ex in CODING_EXAMPLES:
        examples.append(ex)
    for ex in PERSONALITY_EXAMPLES:
        examples.append(ex)
    for ex in MULTITURN_EXAMPLES:
        examples.append(ex)
    r4_total = len(CONSCIOUSNESS_EXAMPLES) + len(CODING_EXAMPLES) + len(PERSONALITY_EXAMPLES) + len(MULTITURN_EXAMPLES)
    print(f"Added {r4_total} round 4 examples ({len(CONSCIOUSNESS_EXAMPLES)} consciousness, {len(CODING_EXAMPLES)} coding, {len(PERSONALITY_EXAMPLES)} personality, {len(MULTITURN_EXAMPLES)} multiturn) -> {len(examples)} total")

    # Convert to JSONL
    all_records = []
    skipped = []
    role_counts = {"tool_calling": 0, "reasoning": 0, "coding": 0}
    for ex in examples:
        cat = ex["cat"]
        role = CATEGORY_ROLES.get(cat, "tool_calling")
        trace = ex["trace"]

        messages = parse_trace_to_messages(trace, role, cat)
        if messages is None:
            skipped.append(ex.get("num", "?"))
            continue

        record = {"messages": messages, "_role": role}
        all_records.append(record)
        role_counts[role] += 1

    print(f"\nConverted: {len(all_records)} examples")
    print(f"Skipped (unparseable): {len(skipped)} — {skipped[:20]}{'...' if len(skipped) > 20 else ''}")
    print(f"Role breakdown: {role_counts}")

    # Strip internal _role tag for output
    def _clean(rec):
        return {"messages": rec["messages"]}

    # Write combined JSONL
    combined_path = out_dir / "regime_combined.jsonl"
    with open(combined_path, "w", encoding="utf-8") as f:
        for rec in all_records:
            f.write(json.dumps(_clean(rec), ensure_ascii=False) + "\n")
    print(f"\nWrote {combined_path} ({len(all_records)} examples)")

    # Write per-role JSONL
    for role_name in ["tool_calling", "reasoning", "coding"]:
        role_records = [r for r in all_records if r["_role"] == role_name]
        if role_records:
            role_path = out_dir / f"regime_{role_name}.jsonl"
            with open(role_path, "w", encoding="utf-8") as f:
                for rec in role_records:
                    f.write(json.dumps(_clean(rec), ensure_ascii=False) + "\n")
            print(f"Wrote {role_path} ({len(role_records)} examples)")

    # Write stats
    stats = {
        "total_extracted": len(examples),
        "total_converted": len(all_records),
        "total_skipped": len(skipped),
        "skipped_nums": skipped,
        "role_counts": role_counts,
        "source": str(src),
        "fixed_examples": list(FIXED_EXAMPLES.keys()),
        "new_examples": [ex["num"] for ex in NEW_EXAMPLES],
        "extra_examples": [ex["num"] for ex in EXTRA_EXAMPLES],
        "round3_examples": [ex["num"] for ex in ROUND3_EXAMPLES],
        "round4_consciousness": [ex["num"] for ex in CONSCIOUSNESS_EXAMPLES],
        "round4_coding": [ex["num"] for ex in CODING_EXAMPLES],
        "round4_personality": [ex["num"] for ex in PERSONALITY_EXAMPLES],
        "round4_multiturn": [ex["num"] for ex in MULTITURN_EXAMPLES],
    }
    stats_path = out_dir / "regime_stats.json"
    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)
    print(f"Wrote {stats_path}")


if __name__ == "__main__":
    main()
