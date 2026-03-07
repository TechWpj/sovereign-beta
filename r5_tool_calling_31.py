"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 31).

Nums 3600-3619 (20 examples).
Focus: screen interaction, window control, browser automation, UI inspection.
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

    # 3600: take a screenshot
    _tc(3600, "Take a screenshot",
        "THOUGHT: G:capture screen | H:none | N:screenshot | T:screen_capture\n"
        "ACTION: screen_capture\n"
        "ACTION_INPUT: {\"region\": \"full\"}\n"
        "OBSERVATION: Screenshot saved: screenshot_20250307_153200.png (1920x1080)\n"
        "ANSWER: Screenshot captured (1920x1080) — saved as `screenshot_20250307_153200.png`."),

    # 3601: capture a specific region
    _tc(3601, "Screenshot just the top-left quarter of my screen",
        "THOUGHT: G:capture top-left quarter | H:none | N:region screenshot | T:screen_capture\n"
        "ACTION: screen_capture\n"
        "ACTION_INPUT: {\"region\": \"0,0,960,540\"}\n"
        "OBSERVATION: Screenshot saved: screenshot_20250307_153215.png (960x540)\n"
        "ANSWER: Captured top-left quarter (960x540) — saved as `screenshot_20250307_153215.png`."),

    # 3602: click at coordinates
    _tc(3602, "Click the Start button",
        "THOUGHT: G:click Start button | H:none | N:mouse click at taskbar | T:screen_interact\n"
        "ACTION: screen_interact\n"
        "ACTION_INPUT: {\"action\": \"click\", \"x\": 24, \"y\": 1060}\n"
        "OBSERVATION: Clicked at (24, 1060)\n"
        "ANSWER: Clicked the Start button."),

    # 3603: type text
    _tc(3603, "Type 'Hello World' into the active window",
        "THOUGHT: G:type text into active window | H:active window | N:keyboard input | T:screen_interact\n"
        "ACTION: screen_interact\n"
        "ACTION_INPUT: {\"action\": \"type\", \"text\": \"Hello World\"}\n"
        "OBSERVATION: Typed: Hello World (11 characters)\n"
        "ANSWER: Typed \"Hello World\" into the active window."),

    # 3604: press a keyboard shortcut
    _tc(3604, "Press Ctrl+S to save",
        "THOUGHT: G:press Ctrl+S | H:none | N:keyboard shortcut | T:screen_interact\n"
        "ACTION: screen_interact\n"
        "ACTION_INPUT: {\"action\": \"key\", \"key\": \"ctrl+s\"}\n"
        "OBSERVATION: Key pressed: ctrl+s\n"
        "ANSWER: Pressed Ctrl+S — file saved."),

    # 3605: move a window
    _tc(3605, "Move the Notepad window to the left half of the screen",
        "THOUGHT: G:move Notepad to left half | H:Notepad window | N:window position | T:window_control\n"
        "ACTION: window_control\n"
        "ACTION_INPUT: {\"action\": \"move\", \"window_name\": \"Notepad\", \"position\": \"left_half\"}\n"
        "OBSERVATION: Moved Notepad to left half (0, 0, 960, 1080)\n"
        "ANSWER: Moved Notepad to the left half of the screen."),

    # 3606: minimize a window
    _tc(3606, "Minimize Discord",
        "THOUGHT: G:minimize Discord window | H:Discord open | N:minimize | T:window_control\n"
        "ACTION: window_control\n"
        "ACTION_INPUT: {\"action\": \"minimize\", \"window_name\": \"Discord\"}\n"
        "OBSERVATION: Minimized: Discord\n"
        "ANSWER: Discord minimized."),

    # 3607: maximize a window
    _tc(3607, "Maximize VS Code",
        "THOUGHT: G:maximize VS Code | H:VS Code open | N:maximize | T:window_control\n"
        "ACTION: window_control\n"
        "ACTION_INPUT: {\"action\": \"maximize\", \"window_name\": \"Visual Studio Code\"}\n"
        "OBSERVATION: Maximized: Visual Studio Code\n"
        "ANSWER: VS Code maximized to full screen."),

    # 3608: close a window
    _tc(3608, "Close the Calculator window",
        "THOUGHT: G:close Calculator | H:Calculator open | N:close window | T:window_control\n"
        "ACTION: window_control\n"
        "ACTION_INPUT: {\"action\": \"close\", \"window_name\": \"Calculator\"}\n"
        "OBSERVATION: Closed: Calculator\n"
        "ANSWER: Calculator closed."),

    # 3609: list all open windows
    _tc(3609, "What windows do I have open?",
        "THOUGHT: G:list open windows | H:none | N:window list | T:window_control\n"
        "ACTION: window_control\n"
        "ACTION_INPUT: {\"action\": \"list\"}\n"
        "OBSERVATION: Open windows:\n  1. Visual Studio Code - prompts.py\n  2. Discord\n  3. Google Chrome - GitHub\n  4. Windows Terminal\n  5. File Explorer - Downloads\n"
        "ANSWER: You have 5 open windows:\n\n1. VS Code (editing prompts.py)\n2. Discord\n3. Chrome (GitHub)\n4. Windows Terminal\n5. File Explorer (Downloads)"),

    # 3610: open a URL in browser
    _tc(3610, "Open GitHub in my browser",
        "THOUGHT: G:open GitHub in browser | H:none | N:browser navigation | T:browser_interact\n"
        "ACTION: browser_interact\n"
        "ACTION_INPUT: {\"action\": \"navigate\", \"url\": \"https://github.com\"}\n"
        "OBSERVATION: Navigated to https://github.com (title: GitHub: Let's build from here)\n"
        "ANSWER: Opened GitHub in your browser."),

    # 3611: click a browser element
    _tc(3611, "Click the Sign In button on the page",
        "THOUGHT: G:click sign in button | H:browser open | N:element click | T:browser_interact\n"
        "ACTION: browser_interact\n"
        "ACTION_INPUT: {\"action\": \"click\", \"selector\": \"a[href='/login']\"}\n"
        "OBSERVATION: Clicked element: a[href='/login'] (Sign in)\n"
        "ANSWER: Clicked the Sign In link — login page should be loading."),

    # 3612: type in a browser form
    _tc(3612, "Type my email in the login field",
        "THOUGHT: G:type email in login form | H:login page | N:form input | T:browser_interact\n"
        "ACTION: browser_interact\n"
        "ACTION_INPUT: {\"action\": \"type\", \"selector\": \"#login_field\", \"text\": \"trey@example.com\"}\n"
        "OBSERVATION: Typed 'trey@example.com' into #login_field\n"
        "ANSWER: Entered your email in the login field."),

    # 3613: get page text
    _tc(3613, "What's on the current browser page?",
        "THOUGHT: G:get browser page content | H:browser open | N:page text | T:browser_interact\n"
        "ACTION: browser_interact\n"
        "ACTION_INPUT: {\"action\": \"get_text\", \"selector\": \"body\"}\n"
        "OBSERVATION: Sign in to GitHub\nUsername or email address\nPassword\nForgot password?\nSign in\nNew to GitHub? Create an account.\n"
        "ANSWER: You're on the GitHub login page. It's asking for username/email and password."),

    # 3614: UI element inspection
    _tc(3614, "Inspect the UI elements of the Settings window",
        "THOUGHT: G:inspect Settings window UI | H:Settings open | N:element tree | T:ui_inspect\n"
        "ACTION: ui_inspect\n"
        "ACTION_INPUT: {\"window_name\": \"Settings\"}\n"
        "OBSERVATION: Window: Settings (UIA)\n  ├─ NavigationView: Categories\n  │   ├─ ListItem: System\n  │   ├─ ListItem: Bluetooth & devices\n  │   ├─ ListItem: Network & internet\n  │   ├─ ListItem: Personalization\n  │   ├─ ListItem: Apps\n  │   └─ ListItem: Privacy & security\n  ├─ Frame: Content\n  │   ├─ Text: System\n  │   ├─ ListItem: Display\n  │   ├─ ListItem: Sound\n  │   ├─ ListItem: Notifications\n  │   └─ ListItem: Power & battery\n  └─ TitleBar: Settings\n"
        "ANSWER: Settings window UI tree:\n\n**Navigation (left):** System, Bluetooth, Network, Personalization, Apps, Privacy\n\n**Content (right):** Currently on System page — showing Display, Sound, Notifications, Power & battery sections."),

    # 3615: verify screen content with VLM
    _tc(3615, "What's currently showing on my screen?",
        "THOUGHT: G:describe current screen | H:none | N:VLM screen analysis | T:verify_screen\n"
        "ACTION: verify_screen\n"
        "ACTION_INPUT: {\"question\": \"Describe what is visible on the screen\"}\n"
        "OBSERVATION: The screen shows Visual Studio Code in the foreground with a Python file open (prompts.py). The left sidebar shows the file explorer with the sovereign_titan project. In the background, Discord is visible with a notification badge. The Windows taskbar at the bottom shows the time as 3:35 PM.\n"
        "ANSWER: Your screen shows:\n- **VS Code** in front — editing `prompts.py` from sovereign_titan\n- **Discord** in the background with a notification\n- Time: 3:35 PM"),

    # 3616: verify specific element on screen
    _tc(3616, "Is there an error message on the screen?",
        "THOUGHT: G:check for errors on screen | H:none | N:VLM error detection | T:verify_screen\n"
        "ACTION: verify_screen\n"
        "ACTION_INPUT: {\"question\": \"Is there any error message, warning dialog, or red error text visible on the screen?\"}\n"
        "OBSERVATION: No error messages or warning dialogs are visible. VS Code shows a clean editor with no red underlines or error indicators in the Problems panel (0 errors, 0 warnings shown in the status bar).\n"
        "ANSWER: No errors on screen. VS Code shows 0 errors, 0 warnings — everything looks clean."),

    # 3617: multi-step: automate form filling
    _mt(3617, "Fill out the contact form on my website",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fill contact form | H:website | N:navigate + fill fields | T:browser_interact S:1/3\n"
        "ACTION: browser_interact\n"
        "ACTION_INPUT: {\"action\": \"navigate\", \"url\": \"http://localhost:3000/contact\"}\n"
        "OBSERVATION: Navigated to http://localhost:3000/contact (title: Contact Us)\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: page loaded | S:2/3 fill form fields\n"
        "ACTION: browser_interact\n"
        "ACTION_INPUT: {\"action\": \"type\", \"selector\": \"#name\", \"text\": \"Trey D\"}\n"
        "OBSERVATION: Typed 'Trey D' into #name\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: name filled | S:3/3 fill email and submit\n"
        "ACTION: browser_interact\n"
        "ACTION_INPUT: {\"action\": \"type\", \"selector\": \"#email\", \"text\": \"trey@example.com\"}\n"
        "OBSERVATION: Typed 'trey@example.com' into #email\n"
        "ANSWER: Filled the contact form with your name and email. The message field is empty — what message would you like to send?\n"
        "<|im_end|>"),

    # 3618: snap windows side by side
    _mt(3618, "Put Chrome and VS Code side by side",
        "<|im_start|>assistant\n"
        "THOUGHT: G:tile Chrome and VS Code | H:both open | N:snap left/right | T:window_control S:1/2\n"
        "ACTION: window_control\n"
        "ACTION_INPUT: {\"action\": \"move\", \"window_name\": \"Visual Studio Code\", \"position\": \"left_half\"}\n"
        "OBSERVATION: Moved Visual Studio Code to left half (0, 0, 960, 1080)\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: VS Code on left | S:2/2 Chrome to right\n"
        "ACTION: window_control\n"
        "ACTION_INPUT: {\"action\": \"move\", \"window_name\": \"Google Chrome\", \"position\": \"right_half\"}\n"
        "OBSERVATION: Moved Google Chrome to right half (960, 0, 960, 1080)\n"
        "ANSWER: Done — VS Code on the left, Chrome on the right.\n"
        "<|im_end|>"),

    # 3619: double-click to open a file
    _tc(3619, "Double-click the report.pdf on the desktop",
        "THOUGHT: G:double-click report.pdf | H:file on desktop | N:double click | T:screen_interact\n"
        "ACTION: screen_interact\n"
        "ACTION_INPUT: {\"action\": \"double_click\", \"x\": 350, \"y\": 420}\n"
        "OBSERVATION: Double-clicked at (350, 420)\n"
        "ANSWER: Double-clicked report.pdf — it should open in your PDF viewer."),
]
