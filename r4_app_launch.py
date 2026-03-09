"""Round 4 -- App Launch Examples (35).

Teaches: AppDiscovery resolve patterns, alias usage, Windows app launches,
game launchers, UWP apps, browser with URLs, multi-word targets, fuzzy matching.
Nums 1535-1569.

Rewritten to R5 cognitive loop format (ECE, TTC, Integrity Check, Predictive Anchor).
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt

# -- examples ---------------------------------------------------------------

APP_LAUNCH_EXAMPLES: List[Dict] = [

    # -- Direct app launches (1535-1544) ------------------------------------

    # 1535: Simple app -- exact name
    _tc(1535, "Open Chrome",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Chrome is a known application, launch command is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Chrome. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process Chrome. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Chrome application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Chrome"}'),

    # 1536: Alias -- vscode
    _tc(1536, "Open VS Code",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- VS Code is a known application, alias 'vscode' resolves correctly\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch vscode. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process code. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Visual Studio Code application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "vscode"}'),

    # 1537: Alias -- calc
    _tc(1537, "Open the calculator",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Calculator is a built-in Windows app, alias 'calc' resolves correctly\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch calc. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process calc. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "calc"}'),

    # 1538: Alias -- edge
    _tc(1538, "Open Edge",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Edge is a known application, alias 'edge' resolves correctly\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch edge. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process msedge. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Microsoft Edge application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "edge"}'),

    # 1539: Multi-word -- File Explorer
    _tc(1539, "Open File Explorer",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- File Explorer is a built-in Windows app, alias 'explorer' resolves correctly\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch explorer. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process explorer. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File Explorer application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "explorer"}'),

    # 1540: Alias -- 7zip
    _tc(1540, "Open 7-Zip",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- 7-Zip is a known application, alias '7zip' resolves correctly\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch 7zip. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process 7zFM. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: 7-Zip application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "7zip"}'),

    # 1541: Exact name -- Discord
    _tc(1541, "Open Discord",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Discord is a known application, launch command is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Discord. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process Discord. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Discord application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Discord"}'),

    # 1542: Exact name -- Spotify
    _tc(1542, "Open Spotify",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Spotify is a known application, launch command is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Spotify. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process Spotify. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Spotify application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Spotify"}'),

    # 1543: Alias -- notepad++ via npp
    _tc(1543, "Open Notepad++",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Notepad++ is a known application, launch command is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Notepad++. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process notepad++. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Notepad++ application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Notepad++"}'),

    # 1544: Windows built-in -- Task Manager
    _tc(1544, "Open Task Manager",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Task Manager is a built-in Windows app, launch command is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch task manager. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process taskmgr. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Task Manager application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "task manager"}'),

    # -- Game launchers (1545-1550) -----------------------------------------

    # 1545: Steam -- exact name
    _tc(1545, "Open Steam",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Steam is a known application, launch command is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Steam. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process Steam. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Steam application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Steam"}'),

    # 1546: RSI Launcher -- alias from "star citizen"
    _tc(1546, "Open Star Citizen",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Star Citizen resolves to RSI Launcher via AppDiscovery\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch star citizen. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process RSI Launcher. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control handles alias resolution automatically.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: RSI Launcher application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "star citizen"}'),

    # 1547: RSI Launcher -- direct alias
    _tc(1547, "Launch the RSI launcher",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- RSI Launcher is a known application, alias resolves correctly\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch rsi launcher. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process rsi launcher. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: RSI Launcher application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "rsi launcher"}'),

    # 1548: RSI -- short alias
    _tc(1548, "Open RSI",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- RSI alias resolves to RSI Launcher via AppDiscovery\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch rsi. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process rsi. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control handles alias resolution automatically.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: RSI Launcher application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "rsi"}'),

    # 1549: Steam game launch -- try system_control first
    _tc(1549, "Launch Cyberpunk 2077",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Cyberpunk 2077 is a known game, likely installed via Steam or GOG\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Cyberpunk 2077. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process with Steam URL. (Risk: Medium, needs app ID)\n"
        "Selection: Option A --- system_control can resolve game names to their launchers.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Cyberpunk 2077 launches successfully via its game launcher.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Cyberpunk 2077"}'),

    # 1550: Epic Games
    _tc(1550, "Open Epic Games Launcher",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Epic Games Launcher is a known application, launch command is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Epic Games Launcher. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process EpicGamesLauncher. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Epic Games Launcher application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Epic Games Launcher"}'),

    # -- Browser with URLs (1551-1556) --------------------------------------

    # 1551: Chrome with URL
    _tc(1551, "Open YouTube in Chrome",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Chrome launch with URL argument is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Chrome with args https://youtube.com. (Risk: Low, Time: Fast)\n"
        "Option B: browser_interact open https://youtube.com. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- user specifically requested Chrome, system_control passes URL as args.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Chrome opens with YouTube loaded at https://youtube.com.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Chrome", "args": "https://youtube.com"}'),

    # 1552: Edge with URL
    _tc(1552, "Open GitHub in Edge",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Edge launch with URL argument is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch edge with args https://github.com. (Risk: Low, Time: Fast)\n"
        "Option B: browser_interact open https://github.com. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- user specifically requested Edge, system_control passes URL as args.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Edge opens with GitHub loaded at https://github.com.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "edge", "args": "https://github.com"}'),

    # 1553: Firefox with URL
    _tc(1553, "Open Reddit in Firefox",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Firefox launch with URL argument is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Firefox with args https://reddit.com. (Risk: Low, Time: Fast)\n"
        "Option B: browser_interact open https://reddit.com. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- user specifically requested Firefox, system_control passes URL as args.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Firefox opens with Reddit loaded at https://reddit.com.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Firefox", "args": "https://reddit.com"}'),

    # 1554: Open a website (no browser specified -- use default)
    _tc(1554, "Open google.com",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- opening a URL in default browser via browser_interact is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact open https://google.com. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process https://google.com. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- browser_interact is the dedicated tool for URL navigation.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Default browser opens with Google loaded at https://google.com.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "open", "url": "https://google.com"}'),

    # 1555: Open a specific URL
    _tc(1555, "Go to https://docs.python.org",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- opening a URL via browser_interact is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact open https://docs.python.org. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process https://docs.python.org. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- browser_interact is the dedicated tool for URL navigation.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Default browser opens with Python docs loaded at https://docs.python.org.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "open", "url": "https://docs.python.org"}'),

    # 1556: Open website and search for something
    _tc(1556, "Search YouTube for Python tutorials",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- YouTube search URL format is well-known and stable\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact open YouTube search URL directly. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for Python tutorials on YouTube. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- direct YouTube search URL provides native results.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Browser opens YouTube search results for Python tutorials.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "open", "url": "https://www.youtube.com/results?search_query=Python+tutorials"}'),

    # -- Casual/natural phrasing (1557-1562) --------------------------------

    # 1557: "Fire up" = launch
    _tc(1557, "Fire up OBS",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- OBS is a known application, launch command is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch obs. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process obs64. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: OBS Studio application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "obs"}'),

    # 1558: "Pull up" = launch
    _tc(1558, "Pull up PowerShell",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- PowerShell is a built-in Windows app, launch command is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch powershell. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process powershell. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: PowerShell application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "powershell"}'),

    # 1559: "Start" = launch
    _tc(1559, "Start Blender",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Blender is a known application, launch command is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Blender. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process blender. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Blender application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Blender"}'),

    # 1560: "Run" = launch
    _tc(1560, "Run terminal",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Windows Terminal is a known application, launch command is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch terminal. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process wt. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Windows Terminal application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "terminal"}'),

    # 1561: "Can you open" = launch
    _tc(1561, "Can you open VLC?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- VLC is a known application, launch command is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch vlc. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process vlc. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: VLC media player application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "vlc"}'),

    # 1562: Implied launch with context
    _tc(1562, "I need Photoshop",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Photoshop is a known application, launch command is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch photoshop. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process photoshop. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Photoshop application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "photoshop"}'),

    # -- Launch + follow-up action (1563-1569) ------------------------------

    # 1563: Launch app then focus its window
    _mt(1563, "Open Notepad and maximize it",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Notepad is a built-in Windows app, launch and maximize are standard operations\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Notepad, then window_control maximize. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process notepad -WindowStyle Maximized. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- two-step approach with dedicated tools is more reliable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Notepad application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Notepad"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Launched Notepad successfully.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Notepad window maximized to fill the screen.\n\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "maximize", "window_name": "Notepad"}<|im_end|>'),

    # 1564: Launch browser and navigate
    _tc(1564, "Open Chrome and go to my email",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Chrome launch with URL argument is standard, 'my email' maps to Gmail\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Chrome with args https://mail.google.com. (Risk: Low, Time: Fast)\n"
        "Option B: Two steps --- launch Chrome, then browser_interact navigate. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- single-step launch with URL args is faster.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Chrome opens with Gmail loaded at https://mail.google.com.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Chrome", "args": "https://mail.google.com"}'),

    # 1565: Launch app, verify it opened
    _mt(1565, "Open Discord -- make sure it started",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Discord is a known application, launch and verify are standard operations\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Discord, then shell verify process. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process discord and check exit code. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- two-step approach with verification is more reliable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Discord application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Discord"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Launched Discord successfully.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Get-Process returns Discord process with Name and Id columns.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process -Name Discord -ErrorAction SilentlyContinue | Select-Object Name, Id"}<|im_end|>'),

    # 1566: Close one app, open another
    _mt(1566, "Close Notepad and open VS Code instead",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- killing and launching apps via system_control is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control kill notepad, then system_control launch vscode. (Risk: Low, Time: Fast)\n"
        "Option B: shell Stop-Process then Start-Process. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for process management.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Notepad process is terminated.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "kill", "target": "notepad"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Killed process: notepad<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Visual Studio Code application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "vscode"}<|im_end|>'),

    # 1567: Launch multiple apps
    _mt(1567, "Open Chrome and Discord",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Chrome and Discord are known applications, launch commands are standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Chrome, then system_control launch Discord. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process for both. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Chrome application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Chrome"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Launched Chrome successfully.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Discord application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Discord"}<|im_end|>'),

    # 1568: App not found fallback -- search then suggest
    _mt(1568, "Open Figma",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Figma is a known application, launch command is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Figma. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process Figma. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Figma application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Figma"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Could not find application: Figma<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Figma is not installed on this system.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: I couldn't find Figma installed on your system. You can:\n"
        "1. **Download it** from https://figma.com/downloads\n"
        "2. **Use the web version** at https://figma.com --- want me to open that?\n"
        "3. If it's installed in a custom location, tell me the path and I'll launch it directly.<|im_end|>"),

    # 1569: Open app with specific file
    _mt(1569, "Open my resume in Word",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- resume location is unknown, must search the filesystem first\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search Documents folder for resume files, then launch Word with the file. (Risk: Low, Time: Moderate)\n"
        "Option B: Launch Word first, then use file dialog. (Risk: Medium, harder to automate)\n"
        "Selection: Option A --- find the file first, then open it directly in Word.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Get-ChildItem returns one or more .docx/.doc files matching 'resume'.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem ~/Documents -Recurse -Include *.docx,*.doc | Where-Object {$_.Name -match \'resume\'} | Select-Object FullName"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: C:\\Users\\treyd\\Documents\\Resume_2025.docx<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- found resume file.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Word opens with Resume_2025.docx loaded.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "WINWORD", "args": "C:\\\\Users\\\\treyd\\\\Documents\\\\Resume_2025.docx"}<|im_end|>'),
]
