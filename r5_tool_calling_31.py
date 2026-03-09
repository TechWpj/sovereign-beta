"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 31).

Nums 3600-3619 (20 examples).
Focus: screen interaction, window control, browser automation, UI inspection.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3600: take a screenshot
    _tc(3600, "Take a screenshot",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- screen contents are live visual data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_capture full region. (Risk: Low, Time: Fast)\n"
        "Option B: shell with PowerShell screenshot script. (Risk: Medium, more complex)\n"
        "Selection: Option A --- screen_capture is purpose-built for screenshots.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Saves a PNG screenshot at full resolution.\n\n"
        "ACTION: screen_capture\n"
        "ACTION_INPUT: {\"region\": \"full\"}"),

    # 3601: capture a specific region
    _tc(3601, "Screenshot just the top-left quarter of my screen",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- need to calculate quarter region coordinates\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_capture with 0,0,960,540 region (half of 1920x1080). (Risk: Low, Time: Fast)\n"
        "Option B: screen_capture full then crop in code. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- direct region capture is more efficient.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Saves a 960x540 PNG of the top-left quarter.\n\n"
        "ACTION: screen_capture\n"
        "ACTION_INPUT: {\"region\": \"0,0,960,540\"}"),

    # 3602: click at coordinates
    _tc(3602, "Click the Start button",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- Start button is typically at bottom-left on Windows 11\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_interact click at taskbar Start position. (Risk: Low, Time: Fast)\n"
        "Option B: screen_interact key with win key. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- direct click at known Start button location.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Click registers at Start button coordinates.\n\n"
        "ACTION: screen_interact\n"
        "ACTION_INPUT: {\"action\": \"click\", \"x\": 24, \"y\": 1060}"),

    # 3603: type text
    _tc(3603, "Type 'Hello World' into the active window",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- keyboard input to active window is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_interact type with text. (Risk: Low, Time: Fast)\n"
        "Option B: clipboard copy then paste. (Risk: Low, handles special chars better)\n"
        "Selection: Option A --- direct typing for short plain text.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Types 11 characters into the currently focused window.\n\n"
        "ACTION: screen_interact\n"
        "ACTION_INPUT: {\"action\": \"type\", \"text\": \"Hello World\"}"),

    # 3604: press a keyboard shortcut
    _tc(3604, "Press Ctrl+S to save",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- Ctrl+S is a universal save shortcut\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_interact key with ctrl+s. (Risk: Low, Time: Fast)\n"
        "Option B: shell with PowerShell SendKeys. (Risk: Medium, less reliable)\n"
        "Selection: Option A --- screen_interact key action is purpose-built for shortcuts.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Sends Ctrl+S keypress to the active window.\n\n"
        "ACTION: screen_interact\n"
        "ACTION_INPUT: {\"action\": \"key\", \"key\": \"ctrl+s\"}"),

    # 3605: move a window
    _tc(3605, "Move the Notepad window to the left half of the screen",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- window positioning is standard window_control\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: window_control move with left_half position. (Risk: Low, Time: Fast)\n"
        "Option B: screen_interact with Win+Left hotkey. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- window_control gives precise positioning.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Notepad window snaps to left half of screen.\n\n"
        "ACTION: window_control\n"
        "ACTION_INPUT: {\"action\": \"move\", \"window_name\": \"Notepad\", \"position\": \"left_half\"}"),

    # 3606: minimize a window
    _tc(3606, "Minimize Discord",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- window minimize is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: window_control minimize Discord. (Risk: Low, Time: Fast)\n"
        "Option B: screen_interact with minimize button click. (Risk: Medium, needs coordinates)\n"
        "Selection: Option A --- window_control by name is reliable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Discord window minimizes to taskbar.\n\n"
        "ACTION: window_control\n"
        "ACTION_INPUT: {\"action\": \"minimize\", \"window_name\": \"Discord\"}"),

    # 3607: maximize a window
    _tc(3607, "Maximize VS Code",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- window maximize is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: window_control maximize Visual Studio Code. (Risk: Low, Time: Fast)\n"
        "Option B: screen_interact double-click title bar. (Risk: Medium, needs coordinates)\n"
        "Selection: Option A --- window_control by name is reliable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: VS Code window maximizes to full screen.\n\n"
        "ACTION: window_control\n"
        "ACTION_INPUT: {\"action\": \"maximize\", \"window_name\": \"Visual Studio Code\"}"),

    # 3608: close a window
    _tc(3608, "Close the Calculator window",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- window close is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: window_control close Calculator. (Risk: Low, Time: Fast)\n"
        "Option B: system_control kill calculator. (Risk: Low but more aggressive)\n"
        "Selection: Option A --- window_control close sends a graceful close.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator window closes gracefully.\n\n"
        "ACTION: window_control\n"
        "ACTION_INPUT: {\"action\": \"close\", \"window_name\": \"Calculator\"}"),

    # 3609: list all open windows
    _tc(3609, "What windows do I have open?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- open windows are runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: window_control list action. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-Process | Where MainWindowTitle. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- window_control list is the dedicated tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns numbered list of open windows with titles.\n\n"
        "ACTION: window_control\n"
        "ACTION_INPUT: {\"action\": \"list\"}"),

    # 3610: open a URL in browser
    _tc(3610, "Open GitHub in my browser",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- GitHub URL is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact navigate to github.com. (Risk: Low, Time: Fast)\n"
        "Option B: system_control launch with URL. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- browser_interact is the dedicated browser tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Browser navigates to GitHub homepage.\n\n"
        "ACTION: browser_interact\n"
        "ACTION_INPUT: {\"action\": \"navigate\", \"url\": \"https://github.com\"}"),

    # 3611: click a browser element
    _tc(3611, "Click the Sign In button on the page",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- GitHub login link selector is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact click with CSS selector. (Risk: Low, Time: Fast)\n"
        "Option B: screen_interact click at estimated position. (Risk: Medium, coordinates may vary)\n"
        "Selection: Option A --- CSS selector is more reliable than coordinate clicking.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Clicks the login link and navigates to sign-in page.\n\n"
        "ACTION: browser_interact\n"
        "ACTION_INPUT: {\"action\": \"click\", \"selector\": \"a[href='/login']\"}"),

    # 3612: type in a browser form
    _tc(3612, "Type my email in the login field",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- login field selector is standard for GitHub\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact type into #login_field. (Risk: Low, Time: Fast)\n"
        "Option B: screen_interact type after clicking field. (Risk: Medium, needs click first)\n"
        "Selection: Option A --- CSS selector targets the exact input element.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Types email address into the login input field.\n\n"
        "ACTION: browser_interact\n"
        "ACTION_INPUT: {\"action\": \"type\", \"selector\": \"#login_field\", \"text\": \"trey@example.com\"}"),

    # 3613: get page text
    _tc(3613, "What's on the current browser page?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- page content is live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact get_text on body. (Risk: Low, Time: Fast)\n"
        "Option B: verify_screen for visual description. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- get_text extracts structured text content.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns text content of the current page body.\n\n"
        "ACTION: browser_interact\n"
        "ACTION_INPUT: {\"action\": \"get_text\", \"selector\": \"body\"}"),

    # 3614: UI element inspection
    _tc(3614, "Inspect the UI elements of the Settings window",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- UI element tree is runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: ui_inspect on Settings window. (Risk: Low, Time: Fast)\n"
        "Option B: verify_screen for visual description. (Risk: Low but less structured)\n"
        "Selection: Option A --- ui_inspect provides structured element tree via UIA.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns hierarchical tree of UI controls in the Settings window.\n\n"
        "ACTION: ui_inspect\n"
        "ACTION_INPUT: {\"window_name\": \"Settings\"}"),

    # 3615: verify screen content with VLM
    _tc(3615, "What's currently showing on my screen?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- screen content is live visual data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: verify_screen with general description question. (Risk: Low, Time: Moderate)\n"
        "Option B: screen_capture then manual inspection. (Risk: Low but no analysis)\n"
        "Selection: Option A --- verify_screen captures and analyzes in one step.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns description of visible applications, windows, and UI state.\n\n"
        "ACTION: verify_screen\n"
        "ACTION_INPUT: {\"question\": \"Describe what is visible on the screen\"}"),

    # 3616: verify specific element on screen
    _tc(3616, "Is there an error message on the screen?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- screen state is live visual data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: verify_screen with targeted error detection question. (Risk: Low, Time: Moderate)\n"
        "Option B: screen_capture + ui_inspect. (Risk: Low, Time: Slower, two steps)\n"
        "Selection: Option A --- VLM can directly answer whether errors are visible.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns yes/no with details about any error dialogs or red indicators.\n\n"
        "ACTION: verify_screen\n"
        "ACTION_INPUT: {\"question\": \"Is there any error message, warning dialog, or red error text visible on the screen?\"}"),

    # 3617: multi-step: automate form filling
    _tc(3617, "Fill out the contact form on my website",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- form structure unknown, must navigate first\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact navigate to form, then fill fields. (Risk: Low, Time: Moderate)\n"
        "Option B: screen_interact with manual clicks and typing. (Risk: Medium, fragile)\n"
        "Selection: Option A --- CSS selectors are more reliable for form interaction.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Contact page loads with form fields for name, email, and message.\n\n"
        "ACTION: browser_interact\n"
        "ACTION_INPUT: {\"action\": \"navigate\", \"url\": \"http://localhost:3000/contact\"}"),

    # 3618: snap windows side by side
    _tc(3618, "Put Chrome and VS Code side by side",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- window positioning is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: window_control move each to left/right half. (Risk: Low, Time: Fast)\n"
        "Option B: screen_interact with Win+Left/Right hotkeys. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- window_control move with position is precise.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: VS Code snaps to left half of screen.\n\n"
        "ACTION: window_control\n"
        "ACTION_INPUT: {\"action\": \"move\", \"window_name\": \"Visual Studio Code\", \"position\": \"left_half\"}"),

    # 3619: double-click to open a file
    _tc(3619, "Double-click the report.pdf on the desktop",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- desktop icon position varies\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_interact double_click at estimated desktop icon position. (Risk: Medium, position may vary)\n"
        "Option B: system_control launch with file path. (Risk: Low, more reliable)\n"
        "Selection: Option A --- user explicitly requested double-click action.\n\n"
        "[INTEGRITY CHECK]\n"
        "The icon position is estimated; if it misses, we can use system_control as fallback.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Double-click opens the PDF in default viewer.\n\n"
        "ACTION: screen_interact\n"
        "ACTION_INPUT: {\"action\": \"double_click\", \"x\": 350, \"y\": 420}"),
]
