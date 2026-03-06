"""Round 4 — App Launch Examples (35).

Teaches: AppDiscovery resolve patterns, alias usage, Windows app launches,
game launchers, UWP apps, browser with URLs, multi-word targets, fuzzy matching.
Nums 1535-1569.
"""

from typing import Dict, List

# ── system prompt ──────────────────────────────────────────────────
_SYS = (
    "You are Sovereign Titan, an AI operating system running on local hardware.\n\n"
    "APP LAUNCHING:\n"
    "- Use system_control with action 'launch' to open applications\n"
    "- The target is the human-readable app name — resolution is automatic\n"
    "- Aliases work: 'vscode' → Visual Studio Code, 'calc' → Calculator, etc.\n"
    "- For browsers with URLs: target is the browser, URL goes in args\n"
    "- UWP/Store apps are supported via shell: URIs\n"
    "- Game launchers: 'steam', 'rsi launcher', 'star citizen' all resolve correctly\n\n"
    "TOOLS AVAILABLE:\n"
    "- system_control: Launch apps, kill processes, manage services, power (action, target, args)\n"
    "- web_search: Search the web (query, max_results)\n"
    "- shell: Execute shell commands (command, timeout)\n"
    "- window_control: Window management (action, window_name, position)\n"
    "- browser_interact: Browser automation (action, url, selector, text)\n\n"
    "FORMAT RULES:\n"
    "1. Use THOUGHT/ACTION/ACTION_INPUT markers — prose does NOTHING\n"
    "2. Compressed THOUGHT: G:<goal> | H:<have> | N:<need> | T:<tool>\n"
    "3. ACTION_INPUT must be valid JSON on a single line\n"
    "4. For 'open X', use system_control launch — don't overthink it\n"
    "5. Never use shell Start-Process when system_control launch works"
)

# ── helpers ────────────────────────────────────────────────────────

def _tc(num: int, user: str, trace: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"<|im_start|>assistant\n{trace}<|im_end|>"
    )}

# ── examples ───────────────────────────────────────────────────────

APP_LAUNCH_EXAMPLES: List[Dict] = [

    # ── Direct app launches (1535-1544) ────────────────────────────

    # 1535: Simple app — exact name
    _tc(1535, "Open Chrome",
        "THOUGHT: G:launch Chrome | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Chrome"}'),

    # 1536: Alias — vscode
    _tc(1536, "Open VS Code",
        "THOUGHT: G:launch VS Code | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "vscode"}'),

    # 1537: Alias — calc
    _tc(1537, "Open the calculator",
        "THOUGHT: G:launch calculator | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "calc"}'),

    # 1538: Alias — edge
    _tc(1538, "Open Edge",
        "THOUGHT: G:launch Edge | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "edge"}'),

    # 1539: Multi-word — File Explorer
    _tc(1539, "Open File Explorer",
        "THOUGHT: G:launch File Explorer | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "explorer"}'),

    # 1540: Alias — 7zip
    _tc(1540, "Open 7-Zip",
        "THOUGHT: G:launch 7-Zip | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "7zip"}'),

    # 1541: Exact name — Discord
    _tc(1541, "Open Discord",
        "THOUGHT: G:launch Discord | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Discord"}'),

    # 1542: Exact name — Spotify
    _tc(1542, "Open Spotify",
        "THOUGHT: G:launch Spotify | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Spotify"}'),

    # 1543: Alias — notepad++ via npp
    _tc(1543, "Open Notepad++",
        "THOUGHT: G:launch Notepad++ | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Notepad++"}'),

    # 1544: Windows built-in — Task Manager
    _tc(1544, "Open Task Manager",
        "THOUGHT: G:launch Task Manager | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "task manager"}'),

    # ── Game launchers (1545-1550) ─────────────────────────────────

    # 1545: Steam — exact name
    _tc(1545, "Open Steam",
        "THOUGHT: G:launch Steam | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Steam"}'),

    # 1546: RSI Launcher — alias from "star citizen"
    _tc(1546, "Open Star Citizen",
        "THOUGHT: G:launch Star Citizen | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "star citizen"}'),

    # 1547: RSI Launcher — direct alias
    _tc(1547, "Launch the RSI launcher",
        "THOUGHT: G:launch RSI launcher | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "rsi launcher"}'),

    # 1548: RSI — short alias
    _tc(1548, "Open RSI",
        "THOUGHT: G:launch RSI | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "rsi"}'),

    # 1549: Steam game launch — search for game first, then open steam URL
    _tc(1549, "Launch Cyberpunk 2077",
        "THOUGHT: G:launch Cyberpunk 2077 | H:likely on Steam | N:try system_control first | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Cyberpunk 2077"}'),

    # 1550: Epic Games
    _tc(1550, "Open Epic Games Launcher",
        "THOUGHT: G:launch Epic Games | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Epic Games Launcher"}'),

    # ── Browser with URLs (1551-1556) ──────────────────────────────

    # 1551: Chrome with URL
    _tc(1551, "Open YouTube in Chrome",
        "THOUGHT: G:open YouTube in Chrome | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Chrome", "args": "https://youtube.com"}'),

    # 1552: Edge with URL
    _tc(1552, "Open GitHub in Edge",
        "THOUGHT: G:open GitHub in Edge | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "edge", "args": "https://github.com"}'),

    # 1553: Firefox with URL
    _tc(1553, "Open Reddit in Firefox",
        "THOUGHT: G:open Reddit in Firefox | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Firefox", "args": "https://reddit.com"}'),

    # 1554: Open a website (no browser specified — use default)
    _tc(1554, "Open google.com",
        "THOUGHT: G:open google.com | OK | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "open", "url": "https://google.com"}'),

    # 1555: Open a specific URL
    _tc(1555, "Go to https://docs.python.org",
        "THOUGHT: G:open Python docs | OK | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "open", "url": "https://docs.python.org"}'),

    # 1556: Open website and search for something
    _tc(1556, "Search YouTube for Python tutorials",
        "THOUGHT: G:search YouTube for Python tutorials | OK | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "open", "url": "https://www.youtube.com/results?search_query=Python+tutorials"}'),

    # ── Casual/natural phrasing (1557-1562) ────────────────────────

    # 1557: "Fire up" = launch
    _tc(1557, "Fire up OBS",
        "THOUGHT: G:launch OBS | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "obs"}'),

    # 1558: "Pull up" = launch
    _tc(1558, "Pull up PowerShell",
        "THOUGHT: G:launch PowerShell | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "powershell"}'),

    # 1559: "Start" = launch
    _tc(1559, "Start Blender",
        "THOUGHT: G:launch Blender | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Blender"}'),

    # 1560: "Run" = launch
    _tc(1560, "Run terminal",
        "THOUGHT: G:launch terminal | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "terminal"}'),

    # 1561: "Can you open" = launch
    _tc(1561, "Can you open VLC?",
        "THOUGHT: G:launch VLC | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "vlc"}'),

    # 1562: Implied launch with context
    _tc(1562, "I need Photoshop",
        "THOUGHT: G:launch Photoshop | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "photoshop"}'),

    # ── Launch + follow-up action (1563-1569) ──────────────────────

    # 1563: Launch app then focus its window
    _tc(1563, "Open Notepad and maximize it",
        "THOUGHT: G:open and maximize Notepad | H:nothing | N:launch first | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Notepad"}\n'
        "OBSERVATION: Launched Notepad successfully.\n"
        "THOUGHT: G:maximize Notepad | H:app launched | N:maximize window | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "maximize", "window_name": "Notepad"}'),

    # 1564: Launch browser and navigate
    _tc(1564, "Open Chrome and go to my email",
        "THOUGHT: G:open Chrome to Gmail | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Chrome", "args": "https://mail.google.com"}'),

    # 1565: Launch app, verify it opened
    _tc(1565, "Open Discord — make sure it started",
        "THOUGHT: G:launch Discord and verify | H:nothing | N:launch first | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Discord"}\n'
        "OBSERVATION: Launched Discord successfully.\n"
        "THOUGHT: G:verify Discord running | H:launch reported success | N:confirm process | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process -Name Discord -ErrorAction SilentlyContinue | Select-Object Name, Id"}'),

    # 1566: Close one app, open another
    _tc(1566, "Close Notepad and open VS Code instead",
        "THOUGHT: G:replace Notepad with VS Code | H:nothing | N:kill Notepad first | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "kill", "target": "notepad"}\n'
        "OBSERVATION: Killed process: notepad\n"
        "THOUGHT: G:launch VS Code | H:Notepad closed | N:open VS Code | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "vscode"}'),

    # 1567: Launch multiple apps
    _tc(1567, "Open Chrome and Discord",
        "THOUGHT: G:launch Chrome and Discord | H:nothing | N:launch Chrome first | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Chrome"}\n'
        "OBSERVATION: Launched Chrome successfully.\n"
        "THOUGHT: G:launch Discord | H:Chrome launched | N:launch Discord | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Discord"}'),

    # 1568: App not found fallback — search then suggest
    _tc(1568, "Open Figma",
        "THOUGHT: G:launch Figma | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Figma"}\n'
        "OBSERVATION: Could not find application: Figma\n"
        "ANSWER: I couldn't find Figma installed on your system. You can:\n"
        "1. **Download it** from https://figma.com/downloads\n"
        "2. **Use the web version** at https://figma.com — want me to open that?\n"
        "3. If it's installed in a custom location, tell me the path and I'll launch it directly."),

    # 1569: Open app with specific file
    _tc(1569, "Open my resume in Word",
        "THOUGHT: G:open resume in Word | H:nothing | N:find resume file | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem ~/Documents -Recurse -Include *.docx,*.doc | Where-Object {$_.Name -match \'resume\'} | Select-Object FullName"}\n'
        "OBSERVATION: C:\\Users\\treyd\\Documents\\Resume_2025.docx\n"
        "THOUGHT: G:open resume in Word | H:found at Documents/Resume_2025.docx | N:launch Word with file | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "WINWORD", "args": "C:\\\\Users\\\\treyd\\\\Documents\\\\Resume_2025.docx"}'),
]
