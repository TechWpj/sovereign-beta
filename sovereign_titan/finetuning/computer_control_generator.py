"""Training data generator for computer control workflows.

Generates ~400 high-quality ReAct-format training examples that teach
the model to control a computer end-to-end with Claude-style step-by-step
reasoning: assess intent → identify gaps → choose tool by elimination →
act → verify critically.

Categories:
    1. Screen Interaction Workflows       (~50 examples)
    2. Browser Automation                 (~40 examples)
    3. Window Management                  (~20 examples)
    4. Long-Horizon Multi-Step Workflows  (~30 examples)
    5. Error Recovery Chains              (~30 examples)
    6. Tool Selection Reasoning           (~30 examples)
    7. Clipboard Operations               (~15 examples)
    8. App Discovery & Launch             (~20 examples)
    9. App-Aware Launch (with app list)   (~50 examples)
   10. Plan-Tracking Multi-Step           (~30 examples)
   11. LOOK-ACT-VERIFY Cycles            (~20 examples)
"""
from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Default tools description for system prompts
_TOOLS_DESCRIPTION = """\
Available Tools:
1. system_control(action, target, params): Control system - start_program, kill_process, list_processes, list_services, start/stop/restart_service, set_resolution, connect/disconnect_wifi, enable/disable_adapter, connect/disconnect_bluetooth, print_file, add/remove_firewall_rule, lock, sleep, shutdown, restart_computer
2. web_search(query, max_results): Search the web
3. web_fetch(url): Fetch webpage content
4. file_read(path): Read file
5. file_write(path, content, mode): Write file
6. file_delete(path, recursive): Delete file
7. calculator(expression): Math calculations
8. code_execute(code, timeout): Run Python code
9. memory_search(query, collection): Search memory
10. system_map(query_type): Hardware/software info
11. audio_control(action, value): Volume/mute/speak
12. software_control(action, package): Install/uninstall
13. screen_capture(region): Screenshots
14. container_control(action, target, command): Docker/WSL
15. shell(command, timeout): PowerShell commands
16. screen_interact(action, x, y, x2, y2, text, keys, clicks, seconds, image_path): See and interact with screen - look, click, type, hotkey, scroll, drag, double_click, right_click, wait, find_text, mouse_position, move_mouse, locate_image
17. browser_interact(action, url, selector, value, text, key, script, timeout): Automate web pages - goto, click, fill, type_text, press, get_text, get_elements, screenshot, wait, evaluate, reload, get_url, hover, select_option, go_back
18. window_control(action, title): Manage application windows
19. clipboard(action, text): Read/write system clipboard"""

_SYSTEM_PROMPT_TEMPLATE = """\
You are Sovereign Titan, an autonomous AI operating system with full system access.

{tools_description}

FORMAT: Always reply with THOUGHT then either ACTION+ACTION_INPUT or ANSWER.

THOUGHT: [your reasoning]
ACTION: [tool_name]
ACTION_INPUT: {{"param": "value"}}

OR

THOUGHT: [your reasoning]
ANSWER: [plain language response]

RULES:
- ACTION_INPUT must be flat JSON with double quotes.
- Do NOT write OBSERVATION — the system provides it.
- One ACTION per turn. Think step-by-step.
- For visual tasks: LOOK → IDENTIFY → ACT → VERIFY."""


def _system_prompt() -> str:
    return _SYSTEM_PROMPT_TEMPLATE.format(tools_description=_TOOLS_DESCRIPTION)


def _make_example(
    user_msg: str,
    thought: str,
    action: str,
    action_input: dict,
    observation: str,
    answer: str,
    final_thought: str = "I have the result.",
) -> dict:
    """Single tool-call example with multi-turn format."""
    return {
        "messages": [
            {"role": "system", "content": _system_prompt()},
            {"role": "user", "content": user_msg},
            {"role": "assistant", "content": (
                f"THOUGHT: {thought}\n"
                f"ACTION: {action}\n"
                f"ACTION_INPUT: {json.dumps(action_input)}"
            )},
            {"role": "user", "content": f"OBSERVATION: {observation}"},
            {"role": "assistant", "content": (
                f"THOUGHT: {final_thought}\n"
                f"ANSWER: {answer}"
            )},
        ]
    }


def _make_multi_step(user_msg: str, steps: List[dict]) -> dict:
    """Multi-step example with multiple tool calls."""
    messages = [
        {"role": "system", "content": _system_prompt()},
        {"role": "user", "content": user_msg},
    ]
    for step in steps:
        if "action" in step:
            messages.append({"role": "assistant", "content": (
                f"THOUGHT: {step['thought']}\n"
                f"ACTION: {step['action']}\n"
                f"ACTION_INPUT: {json.dumps(step['action_input'])}"
            )})
            messages.append({"role": "user", "content": (
                f"OBSERVATION: {step.get('observation', 'Success.')}"
            )})
        if "answer" in step:
            ft = step.get("final_thought", "Task complete.")
            messages.append({"role": "assistant", "content": (
                f"THOUGHT: {ft}\n"
                f"ANSWER: {step['answer']}"
            )})
    return {"messages": messages}


def _make_direct(user_msg: str, thought: str, answer: str) -> dict:
    """Direct answer example (no tool call)."""
    return {
        "messages": [
            {"role": "system", "content": _system_prompt()},
            {"role": "user", "content": user_msg},
            {"role": "assistant", "content": f"THOUGHT: {thought}\nANSWER: {answer}"},
        ]
    }


# =====================================================================
# Category 1: Screen Interaction Workflows (~50)
# =====================================================================

def _screen_interaction_examples() -> List[dict]:
    examples = []

    # -- look → click patterns --
    examples.append(_make_multi_step("Click the Start button", [
        {"thought": "The user wants me to click the Start button. I should look at the screen first to find its location.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Desktop with taskbar at bottom. Start button (Windows logo) at bottom-left corner (~24, 1060). System tray on the right with clock showing 3:45 PM."},
        {"thought": "I can see the Start button at approximately (24, 1060). I'll click there.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 24, "y": 1060},
         "observation": "Clicked at (24, 1060)"},
        {"thought": "I clicked the Start button. Let me verify it opened by looking at the screen.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Start menu is open showing pinned apps (Edge, Chrome, File Explorer, Settings) and recent files. Search bar at top."},
        {"final_thought": "The Start menu is now open. Task complete.",
         "answer": "I clicked the Start button and the Start menu is now open. You can see your pinned apps and recent files."},
    ]))

    examples.append(_make_multi_step("Type 'hello world' in the text field I have open", [
        {"thought": "The user wants me to type text. I should look at the screen first to see where the cursor is.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Notepad is open with an empty document. The cursor is blinking in the text area."},
        {"thought": "I see Notepad is open with the cursor ready. I'll type the text.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "hello world"},
         "observation": "Typed: hello world"},
        {"final_thought": "The text has been typed into Notepad.",
         "answer": "I typed 'hello world' into the Notepad document."},
    ]))

    # -- scroll examples --
    examples.append(_make_example(
        "Scroll down on the page",
        "The user wants to scroll down. I'll use screen_interact with the scroll action. Negative clicks scroll down.",
        "screen_interact", {"action": "scroll", "clicks": -5},
        "Scrolled down 5 clicks",
        "I've scrolled down on the page.",
    ))

    examples.append(_make_example(
        "Scroll up a bit",
        "The user wants to scroll up. Positive clicks scroll up.",
        "screen_interact", {"action": "scroll", "clicks": 3},
        "Scrolled up 3 clicks",
        "I've scrolled up on the page.",
    ))

    examples.append(_make_example(
        "Scroll down in the left panel",
        "The user wants to scroll in a specific area. I should scroll at the coordinates of the left panel. A typical left panel might be around x=200, y=400.",
        "screen_interact", {"action": "scroll", "clicks": -5, "x": 200, "y": 400},
        "Scrolled down 5 clicks at (200, 400)",
        "I scrolled down in the left panel area.",
    ))

    # -- drag examples --
    examples.append(_make_multi_step("Drag the file from the desktop to the folder", [
        {"thought": "I need to see the screen first to identify the file and folder positions.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Desktop with 'report.pdf' icon at (150, 300) and 'Documents' folder at (150, 500)."},
        {"thought": "I can see report.pdf at (150, 300) and the Documents folder at (150, 500). I'll drag from the file to the folder.",
         "action": "screen_interact", "action_input": {"action": "drag", "x": 150, "y": 300, "x2": 150, "y2": 500},
         "observation": "Dragged from (150, 300) to (150, 500)"},
        {"final_thought": "I dragged the file to the folder successfully.",
         "answer": "I dragged report.pdf into the Documents folder."},
    ]))

    # -- double_click examples --
    examples.append(_make_multi_step("Open that file on my desktop", [
        {"thought": "I need to see what's on the desktop first, then double-click the file to open it.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Desktop with icons: 'project.docx' at (80, 200), 'notes.txt' at (80, 320), Recycle Bin at (80, 900)."},
        {"thought": "I see several files. The user said 'that file' which likely refers to the most prominent one — project.docx at (80, 200). I'll double-click to open it.",
         "action": "screen_interact", "action_input": {"action": "double_click", "x": 80, "y": 200},
         "observation": "Double-clicked at (80, 200)"},
        {"final_thought": "I double-clicked the file to open it.",
         "answer": "I double-clicked project.docx to open it. It should be opening in Microsoft Word now."},
    ]))

    # -- right_click examples --
    examples.append(_make_multi_step("Right-click on the desktop and create a new folder", [
        {"thought": "I need to right-click on an empty area of the desktop to get the context menu.",
         "action": "screen_interact", "action_input": {"action": "right_click", "x": 960, "y": 540},
         "observation": "Right-clicked at (960, 540)"},
        {"thought": "The right-click should have opened the context menu. Let me look to find the 'New' option.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Context menu visible with options: View, Sort by, Refresh, New >, Paste, Display settings, Personalize. 'New' is at approximately (1010, 620)."},
        {"thought": "I see the context menu. I need to click 'New' to expand it, then select 'Folder'.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 1010, "y": 620},
         "observation": "Clicked at (1010, 620)"},
        {"thought": "Let me look to see the submenu.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Submenu expanded showing: Folder, Shortcut, Bitmap Image, Text Document, Compressed Folder. 'Folder' is at (~1100, 630)."},
        {"thought": "I see 'Folder' in the submenu. I'll click it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 1100, "y": 630},
         "observation": "Clicked at (1100, 630)"},
        {"final_thought": "A new folder should now appear on the desktop with an editable name.",
         "answer": "I right-clicked on the desktop and created a new folder. You can now type a name for it."},
    ]))

    # -- wait example --
    examples.append(_make_example(
        "Wait a couple seconds for the page to load",
        "The user wants me to pause briefly. I'll wait 2 seconds.",
        "screen_interact", {"action": "wait", "seconds": 2.0},
        "Waited 2.0 seconds",
        "I waited 2 seconds for the page to load.",
    ))

    # -- find_text examples --
    examples.append(_make_example(
        "Is there a 'Submit' button on screen?",
        "The user wants me to check if 'Submit' appears on the screen. I'll use find_text to search for it.",
        "screen_interact", {"action": "find_text", "text": "Submit"},
        "Found 'Submit' on screen. Screen content contains the text. Use 'look' action to see full screen and identify exact coordinates.",
        "Yes, I found a 'Submit' button on the screen. Would you like me to click it?",
    ))

    examples.append(_make_example(
        "Can you find where it says 'Settings' on screen?",
        "I'll search the screen for the text 'Settings' using OCR.",
        "screen_interact", {"action": "find_text", "text": "Settings"},
        "Text 'Settings' was NOT found on screen. The screen currently shows: Desktop with taskbar, Chrome browser showing google.com homepage.",
        "I couldn't find 'Settings' text on the current screen. The screen shows Chrome with the Google homepage. You may need to navigate to a settings page first.",
    ))

    # -- hotkey examples --
    examples.append(_make_example(
        "Save the current document",
        "The user wants to save. The standard keyboard shortcut is Ctrl+S.",
        "screen_interact", {"action": "hotkey", "keys": "ctrl+s"},
        "Pressed: ctrl+s",
        "I pressed Ctrl+S to save the current document.",
    ))

    examples.append(_make_example(
        "Undo my last action",
        "The user wants to undo. I'll press Ctrl+Z.",
        "screen_interact", {"action": "hotkey", "keys": "ctrl+z"},
        "Pressed: ctrl+z",
        "I pressed Ctrl+Z to undo your last action.",
    ))

    examples.append(_make_example(
        "Select all the text",
        "The user wants to select all. I'll press Ctrl+A.",
        "screen_interact", {"action": "hotkey", "keys": "ctrl+a"},
        "Pressed: ctrl+a",
        "I pressed Ctrl+A to select all the text.",
    ))

    # -- click at coordinates --
    examples.append(_make_multi_step("Click the close button on Chrome", [
        {"thought": "I need to find the close button on Chrome. Let me look at the screen.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Chrome browser is open showing YouTube. The window controls (minimize, maximize, close) are in the top-right corner. Close button (X) is at approximately (1898, 12)."},
        {"thought": "I can see Chrome's close button (X) at (1898, 12). I'll click it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 1898, "y": 12},
         "observation": "Clicked at (1898, 12)"},
        {"final_thought": "I clicked the close button. Chrome should be closing now.",
         "answer": "I clicked the close button on Chrome."},
    ]))

    # Additional look-only examples
    examples.append(_make_example(
        "What's on my screen right now?",
        "The user wants to see what's on their screen. I'll use the look action.",
        "screen_interact", {"action": "look"},
        "Screen (1920x1080): Desktop with wallpaper showing a mountain landscape. Taskbar at bottom with pinned apps: Chrome, File Explorer, VS Code, Spotify. System tray shows WiFi connected, volume icon, and clock reading 2:30 PM. One desktop icon visible: Recycle Bin.",
        "Your screen shows the desktop with a mountain landscape wallpaper. The taskbar at the bottom has Chrome, File Explorer, VS Code, and Spotify pinned. The system tray shows you're connected to WiFi and the time is 2:30 PM. The only desktop icon visible is the Recycle Bin.",
    ))

    examples.append(_make_example(
        "What application is currently active?",
        "I need to look at the screen to see which application has focus.",
        "screen_interact", {"action": "look"},
        "Screen (1920x1080): VS Code is open with a Python file 'main.py'. The editor shows import statements and a main function. The file explorer sidebar shows the project structure.",
        "VS Code is currently active, displaying a Python file called 'main.py' with import statements and a main function visible in the editor.",
    ))

    # Type in specific location
    examples.append(_make_multi_step("Click the search bar and type 'Python tutorials'", [
        {"thought": "I need to find the search bar first by looking at the screen.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Chrome browser open on Google. Search bar is centered at approximately (960, 400)."},
        {"thought": "I see the Google search bar at (960, 400). I'll click it first to focus it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 960, "y": 400},
         "observation": "Clicked at (960, 400)"},
        {"thought": "Now I'll type the search query.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "Python tutorials"},
         "observation": "Typed: Python tutorials"},
        {"final_thought": "I've clicked the search bar and typed the query.",
         "answer": "I clicked the search bar and typed 'Python tutorials'. Press Enter to search or I can do it for you."},
    ]))

    # More scroll with verification
    examples.append(_make_multi_step("Scroll to the bottom of this long document", [
        {"thought": "I'll scroll down multiple times to reach the bottom of the document.",
         "action": "screen_interact", "action_input": {"action": "scroll", "clicks": -10},
         "observation": "Scrolled down 10 clicks"},
        {"thought": "Let me scroll more to make sure I reach the bottom.",
         "action": "screen_interact", "action_input": {"action": "scroll", "clicks": -10},
         "observation": "Scrolled down 10 clicks"},
        {"thought": "Let me look at the screen to see if I've reached the bottom.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Document showing the last paragraphs and 'End of Document' marker. Scrollbar thumb is at the very bottom."},
        {"final_thought": "The scrollbar is at the bottom and I can see the end of the document.",
         "answer": "I've scrolled to the bottom of the document. You can see the 'End of Document' marker."},
    ]))

    # Navigate with Tab and Enter
    examples.append(_make_multi_step("Press Tab to move to the next field, then type my email", [
        {"thought": "I'll press Tab to move focus to the next form field.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "tab"},
         "observation": "Pressed: tab"},
        {"thought": "Now I'll type the email address. The user didn't specify which email, so I'll ask.",
         "answer": "I pressed Tab to move to the next field. What email address would you like me to type?"},
    ]))

    # Additional screen interaction patterns
    for user_msg, thought, action_input, obs, answer in [
        ("Click at position 500, 300",
         "The user specified exact coordinates. I'll click there directly.",
         {"action": "click", "x": 500, "y": 300},
         "Clicked at (500, 300)",
         "I clicked at position (500, 300)."),
        ("Double-click the icon at the top left",
         "The user wants to double-click an icon at the top-left area. Top-left of the screen is around (80, 80).",
         {"action": "double_click", "x": 80, "y": 80},
         "Double-clicked at (80, 80)",
         "I double-clicked the icon at the top-left of the screen."),
        ("Right-click on the file",
         "The user wants a right-click context menu. I need to look first to find the file.",
         {"action": "look"},
         "Screen (1920x1080): File Explorer is open showing Documents folder with files: report.pdf at (400, 300), budget.xlsx at (400, 350).",
         "I can see the files in File Explorer. Which file would you like me to right-click — report.pdf or budget.xlsx?"),
        ("Press Enter",
         "The user wants me to press the Enter key.",
         {"action": "hotkey", "keys": "enter"},
         "Pressed: enter",
         "I pressed Enter."),
        ("Press Escape to close this dialog",
         "The user wants to close a dialog with Escape.",
         {"action": "hotkey", "keys": "escape"},
         "Pressed: escape",
         "I pressed Escape to close the dialog."),
        ("Minimize all windows",
         "The user wants to minimize everything. The keyboard shortcut is Win+D (show desktop).",
         {"action": "hotkey", "keys": "win+d"},
         "Pressed: win+d",
         "I pressed Win+D to minimize all windows and show the desktop."),
        ("Take me to the next tab",
         "The user wants to switch browser tabs. Ctrl+Tab switches to the next tab.",
         {"action": "hotkey", "keys": "ctrl+tab"},
         "Pressed: ctrl+tab",
         "I pressed Ctrl+Tab to switch to the next browser tab."),
        ("Zoom in on this page",
         "The user wants to zoom in. Ctrl+= (plus) zooms in on most applications.",
         {"action": "hotkey", "keys": "ctrl+="},
         "Pressed: ctrl+=",
         "I zoomed in on the page using Ctrl+Plus."),
        ("Open Task Manager",
         "The user wants Task Manager. The keyboard shortcut is Ctrl+Shift+Escape.",
         {"action": "hotkey", "keys": "ctrl+shift+escape"},
         "Pressed: ctrl+shift+escape",
         "I pressed Ctrl+Shift+Escape to open Task Manager."),
        ("Wait 5 seconds for the download to finish",
         "The user wants to wait for a download. I'll pause for 5 seconds.",
         {"action": "wait", "seconds": 5.0},
         "Waited 5.0 seconds",
         "I waited 5 seconds. The download should be finished now."),
        ("Check if there's an error message on screen",
         "I'll search the screen for common error text.",
         {"action": "find_text", "text": "error"},
         "Found 'error' on screen. Screen content contains the text. Use 'look' action to see full screen and identify exact coordinates.",
         "Yes, I found an error message on screen. Let me look more closely to read the full error."),
        ("Is the 'Login' button visible?",
         "I'll check if 'Login' text appears on the current screen.",
         {"action": "find_text", "text": "Login"},
         "Text 'Login' was NOT found on screen. The screen currently shows: Chrome browser with a dashboard page showing charts and navigation menu.",
         "I don't see a 'Login' button on the current screen. It appears you're already logged in — the screen shows a dashboard with charts."),
    ]:
        examples.append(_make_example(user_msg, thought, "screen_interact", action_input, obs, answer))

    # -- NEW: Scroll to find a specific element then click it --
    examples.append(_make_multi_step("Scroll down until you find the 'Subscribe' button and click it", [
        {"thought": "I need to scroll down and look for a 'Subscribe' button. Let me first check the current screen.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Chrome browser showing a blog page. Article text visible with headings and paragraphs. No 'Subscribe' button visible in the current viewport."},
        {"thought": "I don't see the Subscribe button yet. I'll scroll down to reveal more content.",
         "action": "screen_interact", "action_input": {"action": "scroll", "clicks": -5},
         "observation": "Scrolled down 5 clicks"},
        {"thought": "Let me check if the Subscribe button is now visible.",
         "action": "screen_interact", "action_input": {"action": "find_text", "text": "Subscribe"},
         "observation": "Text 'Subscribe' was NOT found on screen. The screen currently shows: More article content with images and code blocks."},
        {"thought": "Still not visible. I'll scroll further down.",
         "action": "screen_interact", "action_input": {"action": "scroll", "clicks": -8},
         "observation": "Scrolled down 8 clicks"},
        {"thought": "Let me look again for the Subscribe button.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Bottom of the blog page. Newsletter section visible with email input field and a blue 'Subscribe' button at (~960, 650)."},
        {"thought": "I found the Subscribe button at approximately (960, 650). I'll click it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 960, "y": 650},
         "observation": "Clicked at (960, 650)"},
        {"final_thought": "I scrolled down until I found the Subscribe button and clicked it.",
         "answer": "I scrolled down the page, found the 'Subscribe' button in the newsletter section, and clicked it."},
    ]))

    # -- NEW: Type into specific field by first clicking it --
    examples.append(_make_multi_step("Type my name 'John Smith' into the Name field on the form", [
        {"thought": "I need to find the Name field on a form. Let me look at the screen to identify it.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): A registration form is visible with fields: Name (input at ~600, 300), Email (input at ~600, 360), Password (input at ~600, 420), and a 'Register' button at (~600, 500)."},
        {"thought": "I can see the Name field at approximately (600, 300). I need to click it first to focus the input, then type the name.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 600, "y": 300},
         "observation": "Clicked at (600, 300)"},
        {"thought": "The Name field should now be focused. I'll type the name.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "John Smith"},
         "observation": "Typed: John Smith"},
        {"final_thought": "I clicked the Name field and typed the name successfully.",
         "answer": "I clicked the Name field and typed 'John Smith' into it."},
    ]))

    # -- NEW: Use multiple hotkeys in sequence --
    examples.append(_make_multi_step("Close this application with Alt+F4 and then open Run dialog with Win+R", [
        {"thought": "The user wants two hotkey actions in sequence: first Alt+F4 to close the current application, then Win+R to open the Run dialog.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "alt+F4"},
         "observation": "Pressed: alt+F4"},
        {"thought": "The application should be closing. I'll wait briefly for it to close before opening the Run dialog.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 1.0},
         "observation": "Waited 1.0 seconds"},
        {"thought": "Now I'll open the Run dialog with Win+R.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "win+r"},
         "observation": "Pressed: win+r"},
        {"final_thought": "I pressed Alt+F4 to close the app and Win+R to open the Run dialog.",
         "answer": "Done! I closed the application with Alt+F4 and opened the Run dialog with Win+R. You can type a command to run."},
    ]))

    examples.append(_make_multi_step("Select all text, copy it, then open a new document", [
        {"thought": "The user wants a sequence of hotkeys: Ctrl+A to select all, Ctrl+C to copy, then Ctrl+N for a new document.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+a"},
         "observation": "Pressed: ctrl+a"},
        {"thought": "All text should be selected. Now I'll copy it with Ctrl+C.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+c"},
         "observation": "Pressed: ctrl+c"},
        {"thought": "Text is copied to clipboard. Now I'll create a new document with Ctrl+N.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+n"},
         "observation": "Pressed: ctrl+n"},
        {"final_thought": "I executed the three-step hotkey sequence: select all, copy, new document.",
         "answer": "Done! I selected all text (Ctrl+A), copied it (Ctrl+C), and opened a new document (Ctrl+N). You can paste the copied text with Ctrl+V."},
    ]))

    # -- NEW: Find text then click near its coordinates --
    examples.append(_make_multi_step("Find the text 'Accept Terms' on screen and click it", [
        {"thought": "I need to locate the text 'Accept Terms' on screen. I'll first search for it, then look at the screen to get its coordinates.",
         "action": "screen_interact", "action_input": {"action": "find_text", "text": "Accept Terms"},
         "observation": "Found 'Accept Terms' on screen. Screen content contains the text. Use 'look' action to see full screen and identify exact coordinates."},
        {"thought": "The text is on screen. Let me look to find its exact position.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): A terms of service dialog box centered on screen. Scrollable text area with legal content. At the bottom: a checkbox 'Accept Terms' at (~480, 580) and a 'Continue' button at (~580, 620)."},
        {"thought": "I found 'Accept Terms' as a checkbox at approximately (480, 580). I'll click on it to check the checkbox.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 480, "y": 580},
         "observation": "Clicked at (480, 580)"},
        {"final_thought": "I located the 'Accept Terms' checkbox and clicked it.",
         "answer": "I found and clicked the 'Accept Terms' checkbox on the dialog."},
    ]))

    examples.append(_make_multi_step("Find where it says 'Download' and click the button next to it", [
        {"thought": "I need to find 'Download' text on screen to locate a nearby button. Let me look at the screen.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): A software download page. Header says 'Downloads'. Three options listed vertically: 'Windows (64-bit)' with a blue 'Download' button at (~800, 350), 'macOS' with button at (~800, 420), 'Linux' with button at (~800, 490)."},
        {"thought": "I can see multiple 'Download' buttons. The first one for Windows 64-bit is at approximately (800, 350). I'll click that one since the user is on Windows.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 800, "y": 350},
         "observation": "Clicked at (800, 350)"},
        {"final_thought": "I found the Download section and clicked the Windows 64-bit download button.",
         "answer": "I found the download section and clicked the Windows (64-bit) download button. The download should start shortly."},
    ]))

    # -- NEW: Drag-and-drop files between locations --
    examples.append(_make_multi_step("Drag the photo from the left panel to the right panel", [
        {"thought": "I need to see the screen to identify the photo in the left panel and the target in the right panel.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): A photo management app with two panels. Left panel shows thumbnail images. First photo 'sunset.jpg' at (~200, 300). Right panel labeled 'Favorites' is empty, centered at (~1400, 400)."},
        {"thought": "I can see the photo 'sunset.jpg' at (200, 300) in the left panel and the 'Favorites' area at (1400, 400) in the right panel. I'll drag from the photo to the right panel.",
         "action": "screen_interact", "action_input": {"action": "drag", "x": 200, "y": 300, "x2": 1400, "y2": 400},
         "observation": "Dragged from (200, 300) to (1400, 400)"},
        {"thought": "Let me verify the drag was successful by looking at the screen.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Photo management app. Left panel still shows thumbnails. Right 'Favorites' panel now contains 'sunset.jpg' thumbnail."},
        {"final_thought": "The photo was successfully dragged from the left panel to the Favorites panel.",
         "answer": "I dragged 'sunset.jpg' from the left panel into the Favorites panel on the right."},
    ]))

    examples.append(_make_multi_step("Move the desktop icon to the trash", [
        {"thought": "I need to see the desktop to find the icon and the Recycle Bin location, then drag between them.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Desktop with icons: 'old_backup.zip' at (80, 200), 'readme.txt' at (80, 320). Recycle Bin at (80, 980). Taskbar at bottom."},
        {"thought": "I see 'old_backup.zip' at (80, 200) and the Recycle Bin at (80, 980). I'll drag the file to the Recycle Bin.",
         "action": "screen_interact", "action_input": {"action": "drag", "x": 80, "y": 200, "x2": 80, "y2": 980},
         "observation": "Dragged from (80, 200) to (80, 980)"},
        {"final_thought": "I dragged the file icon to the Recycle Bin.",
         "answer": "I dragged 'old_backup.zip' to the Recycle Bin. It should now be in the trash."},
    ]))

    # -- NEW: Wait for animations then interact --
    examples.append(_make_multi_step("Wait for the splash screen to finish loading then click 'Get Started'", [
        {"thought": "There's a splash screen loading. I need to wait for it to complete before interacting. Let me check the current state.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Application splash screen with logo and a progress bar at 60%. 'Loading assets...' text below the progress bar."},
        {"thought": "The splash screen is still loading at 60%. I'll wait a few seconds for it to finish.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 4.0},
         "observation": "Waited 4.0 seconds"},
        {"thought": "Let me check if the loading is complete now.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Splash screen gone. Welcome screen visible with a large 'Get Started' button at center (~960, 540) and 'Skip Tutorial' link below it."},
        {"thought": "The splash screen has finished and I can see the 'Get Started' button at (960, 540). I'll click it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 960, "y": 540},
         "observation": "Clicked at (960, 540)"},
        {"final_thought": "I waited for the splash screen to finish and clicked 'Get Started'.",
         "answer": "The splash screen finished loading and I clicked the 'Get Started' button."},
    ]))

    examples.append(_make_multi_step("The page is loading, wait for it and then click the first result", [
        {"thought": "I need to wait for the page to finish loading. Let me wait and then check.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 3.0},
         "observation": "Waited 3.0 seconds"},
        {"thought": "Let me look at the screen to see if the page has loaded.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Google search results loaded. First result: 'Python Tutorial - W3Schools' at (~600, 280). Second result: 'Learn Python - Python.org' at (~600, 380)."},
        {"thought": "The page loaded and I can see search results. The first result 'Python Tutorial - W3Schools' is at (600, 280). I'll click it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 600, "y": 280},
         "observation": "Clicked at (600, 280)"},
        {"final_thought": "The page loaded and I clicked the first search result.",
         "answer": "The page finished loading and I clicked the first result: 'Python Tutorial - W3Schools'."},
    ]))

    # -- NEW: Look at screen and describe what apps are running --
    examples.append(_make_multi_step("Look at my screen and tell me what apps are running", [
        {"thought": "The user wants me to observe their screen and identify running applications. I'll use screen_interact to look, and also list windows for a complete picture.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): VS Code is in the foreground with a JavaScript file open. Behind it, Chrome is partially visible showing GitHub. Taskbar at bottom shows active indicators on: Chrome, VS Code, Spotify, Discord, and File Explorer."},
        {"thought": "I can see some apps on screen, but the taskbar indicators show more. Let me also use window_control to get a definitive list.",
         "action": "window_control", "action_input": {"action": "list"},
         "observation": "Open windows (5):\n  [Code] \"index.js - myproject - Visual Studio Code\" (PID 4120)\n  [chrome] \"GitHub - Google Chrome\" (PID 2890)\n  [spotify] \"Discover Weekly - Spotify\" (PID 3456)\n  [Discord] \"Discord\" (PID 5678)\n  [explorer] \"Downloads\" (PID 7890)"},
        {"final_thought": "I have a comprehensive view of all running applications from both the visual screen and the window list.",
         "answer": "You have 5 applications running:\n1. VS Code (foreground) — editing 'index.js' in the 'myproject' folder\n2. Chrome — showing GitHub\n3. Spotify — playing 'Discover Weekly'\n4. Discord — open in the background\n5. File Explorer — showing the Downloads folder"},
    ]))

    examples.append(_make_example(
        "Describe what I'm looking at on my desktop",
        "The user wants a description of their current screen. I'll use the look action to observe.",
        "screen_interact", {"action": "look"},
        "Screen (1920x1080): Desktop visible with a dark abstract wallpaper. Desktop icons in the top-left: Recycle Bin, This PC shortcut, Steam shortcut. Taskbar at bottom with pinned apps: Edge, Chrome, File Explorer, Terminal, Spotify. System tray shows: Bluetooth connected, WiFi full bars, battery 78%, volume icon, and clock showing 9:14 AM.",
        "Your desktop has a dark abstract wallpaper. There are three icons: Recycle Bin, This PC, and Steam. The taskbar has Edge, Chrome, File Explorer, Terminal, and Spotify pinned. System tray shows Bluetooth connected, full WiFi signal, 78% battery, and the time is 9:14 AM.",
    ))

    # -- NEW: Triple-click to select a line --
    examples.append(_make_multi_step("Select the entire line of text and replace it with 'Updated content'", [
        {"thought": "To select an entire line, I can triple-click on it. Let me first look at the screen to see where the text cursor is.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Notepad is open with several lines of text. The cursor appears to be on line 3 which reads 'Old content here' at approximately y=250."},
        {"thought": "I see the line 'Old content here' at around y=250. I'll triple-click at (400, 250) to select the entire line.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 400, "y": 250, "clicks": 3},
         "observation": "Triple-clicked at (400, 250)"},
        {"thought": "The line should be selected. Now I'll type the replacement text, which will overwrite the selection.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "Updated content"},
         "observation": "Typed: Updated content"},
        {"final_thought": "I selected the entire line and replaced it with the new text.",
         "answer": "I selected the entire line and replaced it with 'Updated content'."},
    ]))

    # -- NEW: Keyboard shortcut for print --
    examples.append(_make_example(
        "Print this document",
        "The user wants to print the current document. The standard keyboard shortcut for printing is Ctrl+P.",
        "screen_interact", {"action": "hotkey", "keys": "ctrl+p"},
        "Pressed: ctrl+p",
        "I pressed Ctrl+P to open the print dialog. You can select your printer and adjust settings from there.",
    ))

    # -- NEW: Open file menu with Alt --
    examples.append(_make_multi_step("Open the File menu and click 'Save As'", [
        {"thought": "I need to open the File menu. In most Windows applications, Alt+F opens the File menu, or I can press Alt to activate the menu bar and then click File.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "alt+f"},
         "observation": "Pressed: alt+f"},
        {"thought": "The File menu should be open now. Let me look for the 'Save As' option.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): File menu is open showing: New, Open, Save, Save As..., Print, Exit. 'Save As...' is at approximately (~80, 210)."},
        {"thought": "I see 'Save As...' at (80, 210). I'll click it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 80, "y": 210},
         "observation": "Clicked at (80, 210)"},
        {"final_thought": "I opened the File menu and clicked Save As.",
         "answer": "I opened the File menu and clicked 'Save As'. The Save As dialog should now be open for you to choose a location and filename."},
    ]))

    # -- NEW: Scroll in a specific panel --
    examples.append(_make_multi_step("Scroll down in the chat window on the right side of Discord", [
        {"thought": "The user wants me to scroll in a specific area — the chat window on the right side of Discord. I need to position my scroll action over that area. Let me look first.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Discord is open. Server list on the far left, channel list in the middle-left (~250, 400), and the chat area taking up the right portion (~1100, 500)."},
        {"thought": "The chat area is on the right side, centered around x=1100. I'll scroll down in that area.",
         "action": "screen_interact", "action_input": {"action": "scroll", "clicks": -7, "x": 1100, "y": 500},
         "observation": "Scrolled down 7 clicks at (1100, 500)"},
        {"final_thought": "I scrolled down in the Discord chat area.",
         "answer": "I scrolled down in the Discord chat window. You should see older messages now."},
    ]))

    # -- NEW: Use Win+E to open File Explorer --
    examples.append(_make_example(
        "Open a File Explorer window",
        "I can open File Explorer quickly with the Windows keyboard shortcut Win+E instead of launching an executable.",
        "screen_interact", {"action": "hotkey", "keys": "win+e"},
        "Pressed: win+e",
        "I pressed Win+E to open File Explorer.",
    ))

    # -- NEW: Find and click a link by looking --
    examples.append(_make_multi_step("Find the 'Privacy Policy' link at the bottom of the page and click it", [
        {"thought": "The Privacy Policy link is typically at the bottom of a page. I need to scroll down to the footer area first.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+end"},
         "observation": "Pressed: ctrl+end"},
        {"thought": "I pressed Ctrl+End to jump to the bottom of the page. Now let me look for the Privacy Policy link.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Footer of the website visible. Links: 'Terms of Service' at (~400, 920), 'Privacy Policy' at (~550, 920), 'Contact Us' at (~700, 920). Copyright 2024 at bottom."},
        {"thought": "I found 'Privacy Policy' at approximately (550, 920). I'll click it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 550, "y": 920},
         "observation": "Clicked at (550, 920)"},
        {"final_thought": "I scrolled to the bottom and clicked the Privacy Policy link.",
         "answer": "I scrolled to the bottom of the page and clicked the 'Privacy Policy' link."},
    ]))

    # -- NEW: Interact with notification --
    examples.append(_make_multi_step("I see a notification popup, click the dismiss button on it", [
        {"thought": "Let me look at the screen to find the notification popup and its dismiss button.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): A Windows notification toast in the bottom-right corner showing 'Windows Update: Updates are available'. Dismiss (X) button at (~1880, 930). 'Install now' button below at (~1800, 970)."},
        {"thought": "I see the notification with a dismiss (X) button at (1880, 930). I'll click it to dismiss.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 1880, "y": 930},
         "observation": "Clicked at (1880, 930)"},
        {"final_thought": "I clicked the dismiss button on the Windows Update notification.",
         "answer": "I dismissed the Windows Update notification popup."},
    ]))

    # -- NEW BATCH 2: Additional screen interaction patterns --
    examples.append(_make_multi_step("Hover over the menu item to see the dropdown", [
        {"thought": "I need to hover over a menu item to trigger a dropdown menu. Let me first look at the screen to find the menu.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): A website with a horizontal navigation bar at the top. Menu items: Home (~200, 50), Products (~350, 50), Services (~500, 50), About (~650, 50), Contact (~800, 50)."},
        {"thought": "I can see the menu items. The user likely wants 'Products' or 'Services' since those typically have dropdowns. I'll hover over 'Products' at (350, 50) to trigger its dropdown.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 350, "y": 50},
         "observation": "Clicked at (350, 50)"},
        {"thought": "Let me look to see if the dropdown appeared.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Products dropdown menu expanded showing: Software (~350, 90), Hardware (~350, 120), Accessories (~350, 150), Support (~350, 180)."},
        {"final_thought": "The Products dropdown menu is now visible with four options.",
         "answer": "I clicked on 'Products' and the dropdown menu appeared with options: Software, Hardware, Accessories, and Support. Which one would you like me to click?"},
    ]))

    examples.append(_make_multi_step("Click on the notification bell icon in the top right", [
        {"thought": "I need to find the notification bell icon. It's typically in the top-right area of an application or website. Let me look.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): A web application dashboard. Top-right area shows: search icon at (~1700, 30), bell icon (notification) at (~1760, 30) with a red badge showing '3', and profile avatar at (~1820, 30)."},
        {"thought": "I see the notification bell at approximately (1760, 30) with 3 unread notifications. I'll click it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 1760, "y": 30},
         "observation": "Clicked at (1760, 30)"},
        {"thought": "Let me check what notifications appeared.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Notification dropdown open showing 3 items: 'New comment on your post' (2 min ago), 'Meeting in 30 minutes' (15 min ago), 'System update available' (1 hour ago)."},
        {"final_thought": "I clicked the bell icon and can see 3 notifications.",
         "answer": "I clicked the notification bell. You have 3 notifications:\n1. 'New comment on your post' — 2 min ago\n2. 'Meeting in 30 minutes' — 15 min ago\n3. 'System update available' — 1 hour ago"},
    ]))

    examples.append(_make_example(
        "Press the Windows key to open the Start menu",
        "The user wants to open the Start menu using the Windows key. I'll press the 'win' key.",
        "screen_interact", {"action": "hotkey", "keys": "win"},
        "Pressed: win",
        "I pressed the Windows key to open the Start menu.",
    ))

    examples.append(_make_example(
        "Lock my computer",
        "The user wants to lock their computer. The keyboard shortcut is Win+L.",
        "screen_interact", {"action": "hotkey", "keys": "win+l"},
        "Pressed: win+l",
        "I pressed Win+L to lock your computer.",
    ))

    examples.append(_make_multi_step("Navigate to the search bar in File Explorer and search for 'budget'", [
        {"thought": "I need to see the screen to find File Explorer's search bar. Let me look.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): File Explorer is open showing the Documents folder. Search bar is in the top-right at approximately (~1700, 45)."},
        {"thought": "I see the search bar at (1700, 45). I'll click it to focus it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 1700, "y": 45},
         "observation": "Clicked at (1700, 45)"},
        {"thought": "Now I'll type the search query.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "budget"},
         "observation": "Typed: budget"},
        {"thought": "Press Enter to execute the search.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "enter"},
         "observation": "Pressed: enter"},
        {"final_thought": "I searched for 'budget' in File Explorer.",
         "answer": "I searched for 'budget' in File Explorer. It should now show any files containing 'budget' in their name."},
    ]))

    examples.append(_make_multi_step("Click the minimize button on the current window", [
        {"thought": "I need to find the minimize button on the active window. It's typically in the top-right corner of the window, to the left of maximize and close buttons. Let me look.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): VS Code is the active window. Window control buttons in top-right: minimize (-) at (~1830, 10), maximize at (~1860, 10), close (X) at (~1895, 10)."},
        {"thought": "The minimize button is at approximately (1830, 10). I'll click it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 1830, "y": 10},
         "observation": "Clicked at (1830, 10)"},
        {"final_thought": "I clicked the minimize button on VS Code.",
         "answer": "I clicked the minimize button and the window has been minimized to the taskbar."},
    ]))

    examples.append(_make_example(
        "Take a screenshot of just the active window",
        "To capture just the active window, I can use the Alt+Print Screen keyboard shortcut, which copies the active window to the clipboard.",
        "screen_interact", {"action": "hotkey", "keys": "alt+printscreen"},
        "Pressed: alt+printscreen",
        "I pressed Alt+Print Screen to capture the active window. The screenshot is now on your clipboard — you can paste it into Paint or any image editor with Ctrl+V.",
    ))

    examples.append(_make_multi_step("Use Ctrl+F to find the word 'error' in this document", [
        {"thought": "I'll open the Find dialog with Ctrl+F and then type the search term.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+f"},
         "observation": "Pressed: ctrl+f"},
        {"thought": "The Find dialog should be open. Now I'll type the search word.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "error"},
         "observation": "Typed: error"},
        {"thought": "Let me press Enter to find the first occurrence.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "enter"},
         "observation": "Pressed: enter"},
        {"final_thought": "I opened the Find dialog and searched for 'error'.",
         "answer": "I opened the Find dialog (Ctrl+F) and searched for 'error'. The first match should be highlighted. Press Enter or F3 to find the next occurrence."},
    ]))

    examples.append(_make_multi_step("Switch to the second virtual desktop", [
        {"thought": "Windows supports virtual desktops. To switch to the second desktop, I can use Ctrl+Win+Right arrow to move to the next desktop.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+win+right"},
         "observation": "Pressed: ctrl+win+right"},
        {"thought": "Let me verify which desktop I'm on by looking at the screen.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): A different desktop with only a web browser open. The taskbar is visible at the bottom."},
        {"final_thought": "I switched to the second virtual desktop.",
         "answer": "I switched to the next virtual desktop using Ctrl+Win+Right. You can switch back with Ctrl+Win+Left."},
    ]))

    examples.append(_make_example(
        "Snap this window to the left side of the screen using keyboard",
        "The user wants to snap the current window to the left using keyboard shortcuts. Win+Left arrow snaps the active window to the left half.",
        "screen_interact", {"action": "hotkey", "keys": "win+left"},
        "Pressed: win+left",
        "I pressed Win+Left to snap the current window to the left half of the screen.",
    ))

    # -- NEW BATCH 3: Final screen interaction examples --
    examples.append(_make_example(
        "Zoom out on this page",
        "The user wants to zoom out. Ctrl+Minus zooms out in most applications.",
        "screen_interact", {"action": "hotkey", "keys": "ctrl+-"},
        "Pressed: ctrl+-",
        "I zoomed out on the page using Ctrl+Minus.",
    ))

    examples.append(_make_example(
        "Reset the zoom level to default",
        "The user wants to reset zoom to 100%. Ctrl+0 resets zoom in most browsers and editors.",
        "screen_interact", {"action": "hotkey", "keys": "ctrl+0"},
        "Pressed: ctrl+0",
        "I reset the zoom level to the default (100%) using Ctrl+0.",
    ))

    examples.append(_make_multi_step("Click the checkbox next to 'I agree to the terms'", [
        {"thought": "I need to find the checkbox for 'I agree to the terms'. Let me look at the screen.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): A sign-up form with various fields. At the bottom: a checkbox at (~420, 550) next to text 'I agree to the terms and conditions'. Below that is a 'Sign Up' button at (~500, 600)."},
        {"thought": "I see the checkbox at (420, 550). I'll click on it to check it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 420, "y": 550},
         "observation": "Clicked at (420, 550)"},
        {"final_thought": "I clicked the terms agreement checkbox.",
         "answer": "I clicked the checkbox next to 'I agree to the terms and conditions'."},
    ]))

    return examples


# =====================================================================
# Category 2: Browser Automation (~40)
# =====================================================================

def _browser_automation_examples() -> List[dict]:
    examples = []

    # -- goto + fill + click --
    examples.append(_make_multi_step("Go to Google and search for 'machine learning'", [
        {"thought": "I'll navigate to Google using browser_interact, then fill the search box and submit.",
         "action": "browser_interact", "action_input": {"action": "goto", "url": "https://www.google.com"},
         "observation": "Navigated to https://www.google.com — page title: \"Google\""},
        {"thought": "Now I need to fill the search box. Google's search input has the name attribute 'q'.",
         "action": "browser_interact", "action_input": {"action": "fill", "selector": "input[name='q']", "value": "machine learning"},
         "observation": "Filled input[name='q'] with: machine learning"},
        {"thought": "Now I'll press Enter to submit the search.",
         "action": "browser_interact", "action_input": {"action": "press", "key": "Enter"},
         "observation": "Pressed key: Enter"},
        {"thought": "The search should be complete. Let me get the page text to see results.",
         "action": "browser_interact", "action_input": {"action": "get_text"},
         "observation": "Page text:\nMachine learning - Wikipedia\nMachine learning (ML) is a field of study in artificial intelligence...\nMachine Learning | Coursera\nLearn machine learning from top universities...\nWhat is Machine Learning? | IBM\n..."},
        {"final_thought": "I've navigated to Google, searched for 'machine learning', and can see the results.",
         "answer": "I searched Google for 'machine learning'. The top results include:\n1. Machine Learning - Wikipedia\n2. Machine Learning | Coursera\n3. What is Machine Learning? | IBM\nWould you like me to click on any of these?"},
    ]))

    # -- login form --
    examples.append(_make_multi_step("Fill in the login form with username 'john' and password 'secret123'", [
        {"thought": "I need to fill the username and password fields on the login form. Let me first check what elements are available.",
         "action": "browser_interact", "action_input": {"action": "get_elements", "selector": "input"},
         "observation": "Elements matching 'input' (3 found):\n  1. <input> \"\" (visible) type=text name=username\n  2. <input> \"\" (visible) type=password name=password\n  3. <input> \"Login\" (visible) type=submit"},
        {"thought": "I see the form has username, password, and submit inputs. I'll fill the username first.",
         "action": "browser_interact", "action_input": {"action": "fill", "selector": "input[name='username']", "value": "john"},
         "observation": "Filled input[name='username'] with: john"},
        {"thought": "Now the password field.",
         "action": "browser_interact", "action_input": {"action": "fill", "selector": "input[name='password']", "value": "secret123"},
         "observation": "Filled input[name='password'] with: secret123"},
        {"thought": "Both fields are filled. I'll click the submit button.",
         "action": "browser_interact", "action_input": {"action": "click", "selector": "input[type='submit']"},
         "observation": "Clicked element: input[type='submit']"},
        {"final_thought": "I've filled in both fields and submitted the login form.",
         "answer": "I filled in the login form with username 'john' and password 'secret123' and clicked the Login button."},
    ]))

    # -- get_text --
    examples.append(_make_example(
        "What does the current web page say?",
        "The user wants to read the current page content. I'll use browser_interact to get the page text.",
        "browser_interact", {"action": "get_text"},
        "Page text:\nWelcome to OpenAI\nResearch, Products, Safety, Company\nCreating safe AGI that benefits all of humanity...",
        "The current web page is OpenAI's homepage. It says 'Welcome to OpenAI' with navigation for Research, Products, Safety, and Company. The tagline is 'Creating safe AGI that benefits all of humanity'.",
    ))

    # -- evaluate JavaScript --
    examples.append(_make_example(
        "What's the current page URL?",
        "I'll run JavaScript to get the current URL from the browser.",
        "browser_interact", {"action": "evaluate", "script": "window.location.href"},
        "JavaScript result: https://www.example.com/dashboard",
        "The current page URL is https://www.example.com/dashboard",
    ))

    # -- wait for element --
    examples.append(_make_example(
        "Wait for the loading spinner to disappear",
        "I'll wait for the loading element to appear and then disappear, or wait for the main content to appear.",
        "browser_interact", {"action": "wait", "selector": ".content-loaded", "timeout": 10000},
        "Element appeared: .content-loaded",
        "The page has finished loading — the content is now visible.",
    ))

    # -- screenshot --
    examples.append(_make_example(
        "Take a screenshot of the web page",
        "I'll capture a screenshot of the current browser page.",
        "browser_interact", {"action": "screenshot"},
        "Browser screenshot saved to: C:\\Users\\treyd\\AppData\\Local\\Temp\\screenshot_001.png",
        "I took a screenshot of the web page. It's saved to the temp directory.",
    ))

    # -- navigate and extract --
    examples.append(_make_multi_step("Go to Wikipedia and get the first paragraph about Python", [
        {"thought": "I'll navigate to the Python Wikipedia page directly.",
         "action": "browser_interact", "action_input": {"action": "goto", "url": "https://en.wikipedia.org/wiki/Python_(programming_language)"},
         "observation": "Navigated to https://en.wikipedia.org/wiki/Python_(programming_language) — page title: \"Python (programming language) - Wikipedia\""},
        {"thought": "Now I'll get the text of the first paragraph using JavaScript to be precise.",
         "action": "browser_interact", "action_input": {"action": "evaluate", "script": "document.querySelector('.mw-parser-output > p:not(.mw-empty-elt)').textContent"},
         "observation": "JavaScript result: Python is a high-level, general-purpose programming language. Its design philosophy emphasizes code readability with the use of significant indentation."},
        {"final_thought": "I successfully retrieved the first paragraph from the Wikipedia article.",
         "answer": "Here's the first paragraph from Wikipedia about Python:\n\n\"Python is a high-level, general-purpose programming language. Its design philosophy emphasizes code readability with the use of significant indentation.\""},
    ]))

    # Additional browser examples
    for user_msg, thought, action, action_input, obs, answer in [
        ("Navigate to https://github.com",
         "The user wants to open GitHub in the browser. I'll use browser_interact to navigate there.",
         "browser_interact", {"action": "goto", "url": "https://github.com"},
         "Navigated to https://github.com — page title: \"GitHub: Let's build from here\"",
         "I've navigated to GitHub. The page title is 'GitHub: Let's build from here'."),

        ("Click the sign-in button",
         "I need to find and click the sign-in button. Let me look for it by a common selector.",
         "browser_interact", {"action": "click", "selector": "a[href='/login']"},
         "Clicked element: a[href='/login']",
         "I clicked the sign-in button. The login page should now be loading."),

        ("Type my email slowly into the input",
         "The user wants character-by-character typing. I'll use type_text instead of fill. But I need to know the email and selector.",
         "browser_interact", {"action": "get_elements", "selector": "input[type='email'], input[name='email']"},
         "Elements matching 'input[type='email'], input[name='email']' (1 found):\n  1. <input> \"\" (visible) type=email name=email",
         "I found the email input field. What email address would you like me to type?"),

        ("Get all the links on this page",
         "I'll query for all anchor elements to get the links.",
         "browser_interact", {"action": "get_elements", "selector": "a[href]"},
         "Elements matching 'a[href]' (15 found):\n  1. <a> \"Home\" (visible)\n  2. <a> \"About\" (visible)\n  3. <a> \"Products\" (visible)\n  4. <a> \"Contact\" (visible)\n  5. <a> \"Blog\" (visible)\n  6-15: (more links)",
         "The page has 15 links. The main visible ones are: Home, About, Products, Contact, and Blog."),

        ("Run this JavaScript: document.title",
         "The user wants to run JavaScript to get the page title.",
         "browser_interact", {"action": "evaluate", "script": "document.title"},
         "JavaScript result: My Dashboard - App",
         "The page title is 'My Dashboard - App'."),

        ("Check if there's a button with text 'Submit'",
         "I'll search for button elements containing 'Submit'.",
         "browser_interact", {"action": "get_elements", "selector": "button"},
         "Elements matching 'button' (3 found):\n  1. <button> \"Cancel\" (visible)\n  2. <button> \"Submit\" (visible)\n  3. <button> \"Reset\" (hidden)",
         "Yes, there's a visible 'Submit' button on the page. There's also a 'Cancel' button and a hidden 'Reset' button."),

        ("Wait for the results to load",
         "I'll wait for a results container to appear on the page.",
         "browser_interact", {"action": "wait", "selector": "#results, .results, [data-results]", "timeout": 15000},
         "Element appeared: #results, .results, [data-results]",
         "The results have loaded and are now visible on the page."),

        ("Press Escape to close this popup",
         "I'll press the Escape key in the browser to close the popup.",
         "browser_interact", {"action": "press", "key": "Escape"},
         "Pressed key: Escape",
         "I pressed Escape to close the popup."),
    ]:
        examples.append(_make_example(user_msg, thought, action, action_input, obs, answer))

    # Multi-step: fill a contact form
    examples.append(_make_multi_step("Fill out the contact form with name 'Alice', email 'alice@example.com', message 'Hello'", [
        {"thought": "I need to fill multiple form fields. Let me see what inputs are available.",
         "action": "browser_interact", "action_input": {"action": "get_elements", "selector": "input, textarea"},
         "observation": "Elements matching 'input, textarea' (4 found):\n  1. <input> \"\" (visible) name=name\n  2. <input> \"\" (visible) name=email\n  3. <textarea> \"\" (visible) name=message\n  4. <input> \"Send\" (visible) type=submit"},
        {"thought": "I see name, email, message fields and a submit button. I'll fill them in order.",
         "action": "browser_interact", "action_input": {"action": "fill", "selector": "input[name='name']", "value": "Alice"},
         "observation": "Filled input[name='name'] with: Alice"},
        {"thought": "Name filled. Now the email.",
         "action": "browser_interact", "action_input": {"action": "fill", "selector": "input[name='email']", "value": "alice@example.com"},
         "observation": "Filled input[name='email'] with: alice@example.com"},
        {"thought": "Email filled. Now the message in the textarea.",
         "action": "browser_interact", "action_input": {"action": "fill", "selector": "textarea[name='message']", "value": "Hello"},
         "observation": "Filled textarea[name='message'] with: Hello"},
        {"thought": "All fields filled. I'll submit the form.",
         "action": "browser_interact", "action_input": {"action": "click", "selector": "input[type='submit']"},
         "observation": "Clicked element: input[type='submit']"},
        {"final_thought": "Contact form submitted successfully.",
         "answer": "I filled out the contact form with name 'Alice', email 'alice@example.com', and message 'Hello', then submitted it."},
    ]))

    # Multi-step: navigate multi-page
    examples.append(_make_multi_step("Go to the pricing page and find the Pro plan price", [
        {"thought": "I need to navigate to the pricing page. Let me first check for a pricing link.",
         "action": "browser_interact", "action_input": {"action": "get_elements", "selector": "a"},
         "observation": "Elements matching 'a' (8 found):\n  1. <a> \"Home\" (visible)\n  2. <a> \"Features\" (visible)\n  3. <a> \"Pricing\" (visible)\n  4. <a> \"About\" (visible)"},
        {"thought": "I see a 'Pricing' link. I'll click it.",
         "action": "browser_interact", "action_input": {"action": "click", "selector": "a:has-text('Pricing')"},
         "observation": "Clicked element: a:has-text('Pricing')"},
        {"thought": "Let me get the page text to find the Pro plan pricing.",
         "action": "browser_interact", "action_input": {"action": "get_text"},
         "observation": "Page text:\nPricing Plans\nStarter - $9/month\nBasic features, 1 user\nPro - $29/month\nAll features, 5 users, priority support\nEnterprise - Contact us\nCustom solutions"},
        {"final_thought": "I found the pricing information. The Pro plan is $29/month.",
         "answer": "The Pro plan costs $29/month and includes all features, 5 users, and priority support. The Starter plan is $9/month and Enterprise is custom pricing."},
    ]))

    # -- NEW: Navigate to Amazon and search --
    examples.append(_make_multi_step("Go to Amazon and search for wireless headphones", [
        {"thought": "I'll navigate to Amazon first, then search for wireless headphones.",
         "action": "browser_interact", "action_input": {"action": "goto", "url": "https://www.amazon.com"},
         "observation": "Navigated to https://www.amazon.com — page title: \"Amazon.com. Spend less. Smile more.\""},
        {"thought": "Now I need to fill the search box. Amazon's search input has the ID 'twotabsearchtextbox'.",
         "action": "browser_interact", "action_input": {"action": "fill", "selector": "#twotabsearchtextbox", "value": "wireless headphones"},
         "observation": "Filled #twotabsearchtextbox with: wireless headphones"},
        {"thought": "Now I'll submit the search by pressing Enter.",
         "action": "browser_interact", "action_input": {"action": "press", "key": "Enter"},
         "observation": "Pressed key: Enter"},
        {"thought": "Let me get the page text to see search results.",
         "action": "browser_interact", "action_input": {"action": "get_text"},
         "observation": "Page text:\nResults for \"wireless headphones\"\nSony WH-1000XM5 - $348.00 - 4.7 stars\nApple AirPods Max - $449.00 - 4.6 stars\nBose QuietComfort 45 - $279.00 - 4.5 stars\n1-16 of over 10,000 results"},
        {"final_thought": "I searched Amazon for wireless headphones and got results.",
         "answer": "I searched Amazon for 'wireless headphones'. Top results:\n1. Sony WH-1000XM5 — $348.00 (4.7 stars)\n2. Apple AirPods Max — $449.00 (4.6 stars)\n3. Bose QuietComfort 45 — $279.00 (4.5 stars)\nWould you like me to click on any of these?"},
    ]))

    # -- NEW: Navigate to Reddit --
    examples.append(_make_multi_step("Open Reddit and go to the r/python subreddit", [
        {"thought": "I'll navigate directly to the r/python subreddit URL.",
         "action": "browser_interact", "action_input": {"action": "goto", "url": "https://www.reddit.com/r/python"},
         "observation": "Navigated to https://www.reddit.com/r/python — page title: \"r/Python\""},
        {"thought": "Let me get the page content to see the top posts.",
         "action": "browser_interact", "action_input": {"action": "get_text"},
         "observation": "Page text:\nr/Python - 1.2M members\nHot posts:\n1. New Python 3.13 features you should know about - 2.4k upvotes\n2. I built a CLI tool in Python that saves me 3 hours a day - 1.8k upvotes\n3. Best practices for Python project structure in 2024 - 1.1k upvotes"},
        {"final_thought": "I navigated to the r/python subreddit and can see the top posts.",
         "answer": "I opened the r/Python subreddit (1.2M members). Top hot posts:\n1. 'New Python 3.13 features you should know about' — 2.4k upvotes\n2. 'I built a CLI tool in Python that saves me 3 hours a day' — 1.8k upvotes\n3. 'Best practices for Python project structure in 2024' — 1.1k upvotes"},
    ]))

    # -- NEW: Navigate to GitHub repo --
    examples.append(_make_multi_step("Go to the GitHub page for the requests library", [
        {"thought": "The Python requests library is at github.com/psf/requests. I'll navigate there.",
         "action": "browser_interact", "action_input": {"action": "goto", "url": "https://github.com/psf/requests"},
         "observation": "Navigated to https://github.com/psf/requests — page title: \"GitHub - psf/requests: A simple, yet elegant, HTTP library.\""},
        {"thought": "Let me get some information from the page.",
         "action": "browser_interact", "action_input": {"action": "evaluate", "script": "document.querySelector('.about p')?.textContent || document.querySelector('[data-testid=\"about-description\"]')?.textContent || 'No description found'"},
         "observation": "JavaScript result: A simple, yet elegant, HTTP library."},
        {"final_thought": "I navigated to the requests GitHub repository.",
         "answer": "I opened the GitHub page for the requests library (psf/requests). It's described as 'A simple, yet elegant, HTTP library.' You can browse the code, issues, and pull requests from here."},
    ]))

    # -- NEW: Fill complex address form --
    examples.append(_make_multi_step("Fill in the shipping address form with: 123 Main St, Apt 4B, New York, NY 10001", [
        {"thought": "I need to fill multiple address fields. Let me first discover the form elements on the page.",
         "action": "browser_interact", "action_input": {"action": "get_elements", "selector": "input, select"},
         "observation": "Elements matching 'input, select' (7 found):\n  1. <input> \"\" (visible) name=street_address placeholder=\"Street Address\"\n  2. <input> \"\" (visible) name=apt placeholder=\"Apt/Suite\"\n  3. <input> \"\" (visible) name=city placeholder=\"City\"\n  4. <select> \"State\" (visible) name=state\n  5. <input> \"\" (visible) name=zip placeholder=\"ZIP Code\"\n  6. <input> \"\" (visible) name=phone placeholder=\"Phone\"\n  7. <input> \"Continue\" (visible) type=submit"},
        {"thought": "I see all the address fields. I'll fill them one by one starting with the street address.",
         "action": "browser_interact", "action_input": {"action": "fill", "selector": "input[name='street_address']", "value": "123 Main St"},
         "observation": "Filled input[name='street_address'] with: 123 Main St"},
        {"thought": "Street address done. Now the apartment.",
         "action": "browser_interact", "action_input": {"action": "fill", "selector": "input[name='apt']", "value": "Apt 4B"},
         "observation": "Filled input[name='apt'] with: Apt 4B"},
        {"thought": "Now the city.",
         "action": "browser_interact", "action_input": {"action": "fill", "selector": "input[name='city']", "value": "New York"},
         "observation": "Filled input[name='city'] with: New York"},
        {"thought": "Now I need to select the state from the dropdown. I'll use evaluate to set it.",
         "action": "browser_interact", "action_input": {"action": "evaluate", "script": "document.querySelector('select[name=state]').value = 'NY'; document.querySelector('select[name=state]').dispatchEvent(new Event('change'))"},
         "observation": "JavaScript result: undefined"},
        {"thought": "State selected. Now the ZIP code.",
         "action": "browser_interact", "action_input": {"action": "fill", "selector": "input[name='zip']", "value": "10001"},
         "observation": "Filled input[name='zip'] with: 10001"},
        {"final_thought": "I filled in all the address fields: street, apt, city, state, and ZIP.",
         "answer": "I filled in the shipping address form:\n- Street: 123 Main St\n- Apt: 4B\n- City: New York\n- State: NY\n- ZIP: 10001\nThe phone field was left empty. Would you like me to add a phone number and submit?"},
    ]))

    # -- NEW: Multi-page checkout flow --
    examples.append(_make_multi_step("Click 'Proceed to Checkout' and complete the payment with card ending 4242", [
        {"thought": "Step 1: Find and click the 'Proceed to Checkout' button.",
         "action": "browser_interact", "action_input": {"action": "click", "selector": "button:has-text('Proceed to Checkout'), a:has-text('Proceed to Checkout')"},
         "observation": "Clicked element: button:has-text('Proceed to Checkout'), a:has-text('Proceed to Checkout')"},
        {"thought": "Step 2: Wait for the checkout page to load.",
         "action": "browser_interact", "action_input": {"action": "wait", "selector": "#payment-section, .payment-form, [data-section='payment']", "timeout": 10000},
         "observation": "Element appeared: #payment-section, .payment-form, [data-section='payment']"},
        {"thought": "Step 3: Let me see what payment options are available.",
         "action": "browser_interact", "action_input": {"action": "get_text"},
         "observation": "Page text:\nCheckout - Payment\nSaved Payment Methods:\n- Visa ending in 4242 (default)\n- Mastercard ending in 8888\n[Place Order] button"},
        {"thought": "The card ending in 4242 is already the default. I just need to click 'Place Order'.",
         "action": "browser_interact", "action_input": {"action": "click", "selector": "button:has-text('Place Order')"},
         "observation": "Clicked element: button:has-text('Place Order')"},
        {"thought": "Let me check if the order was confirmed.",
         "action": "browser_interact", "action_input": {"action": "get_text"},
         "observation": "Page text:\nOrder Confirmed!\nThank you for your purchase. Order #12345 has been placed.\nEstimated delivery: Jan 15-18"},
        {"final_thought": "The checkout is complete and the order was confirmed.",
         "answer": "Checkout complete! Your order #12345 has been placed using the Visa ending in 4242. Estimated delivery is Jan 15-18."},
    ]))

    # -- NEW: Extract data from a table --
    examples.append(_make_multi_step("Read the data from the pricing comparison table on this page", [
        {"thought": "I need to extract table data from the page. Let me first check if there's a table element.",
         "action": "browser_interact", "action_input": {"action": "get_elements", "selector": "table"},
         "observation": "Elements matching 'table' (1 found):\n  1. <table> \"\" (visible) class=pricing-table"},
        {"thought": "There's a pricing table. Let me extract its content using JavaScript for clean formatting.",
         "action": "browser_interact", "action_input": {"action": "evaluate", "script": "Array.from(document.querySelectorAll('.pricing-table tr')).map(row => Array.from(row.cells).map(cell => cell.textContent.trim()).join(' | ')).join('\\n')"},
         "observation": "JavaScript result: Feature | Basic | Pro | Enterprise\nStorage | 5 GB | 50 GB | Unlimited\nUsers | 1 | 10 | Unlimited\nAPI Access | No | Yes | Yes\nSupport | Email | Priority | Dedicated\nPrice | $0/mo | $19/mo | $99/mo"},
        {"final_thought": "I extracted the pricing comparison table data successfully.",
         "answer": "Here's the pricing comparison table:\n\n| Feature | Basic | Pro | Enterprise |\n|---------|-------|-----|------------|\n| Storage | 5 GB | 50 GB | Unlimited |\n| Users | 1 | 10 | Unlimited |\n| API Access | No | Yes | Yes |\n| Support | Email | Priority | Dedicated |\n| Price | $0/mo | $19/mo | $99/mo |"},
    ]))

    # -- NEW: Wait for AJAX content to load --
    examples.append(_make_multi_step("Click 'Load More' and wait for the new content to appear", [
        {"thought": "I'll click the 'Load More' button and then wait for new content to appear on the page.",
         "action": "browser_interact", "action_input": {"action": "click", "selector": "button:has-text('Load More'), .load-more-btn"},
         "observation": "Clicked element: button:has-text('Load More'), .load-more-btn"},
        {"thought": "The AJAX request should be in flight. I'll wait for a loading spinner to disappear or new content to render.",
         "action": "browser_interact", "action_input": {"action": "wait", "selector": ".item:nth-child(11)", "timeout": 10000},
         "observation": "Element appeared: .item:nth-child(11)"},
        {"thought": "New items have loaded. Let me check how many items are now visible.",
         "action": "browser_interact", "action_input": {"action": "evaluate", "script": "document.querySelectorAll('.item').length"},
         "observation": "JavaScript result: 20"},
        {"final_thought": "I clicked Load More and the page now shows 20 items (up from 10).",
         "answer": "I clicked 'Load More' and waited for the content to load. The page now shows 20 items."},
    ]))

    # -- NEW: Handle dropdown/select element --
    examples.append(_make_multi_step("Select 'United States' from the country dropdown", [
        {"thought": "I need to interact with a dropdown/select element. Let me find it first.",
         "action": "browser_interact", "action_input": {"action": "get_elements", "selector": "select"},
         "observation": "Elements matching 'select' (2 found):\n  1. <select> \"Country\" (visible) name=country id=country\n  2. <select> \"Language\" (visible) name=language"},
        {"thought": "I see a country dropdown with id='country'. I'll use JavaScript to select 'United States' by setting the value and triggering the change event.",
         "action": "browser_interact", "action_input": {"action": "evaluate", "script": "const sel = document.getElementById('country'); sel.value = 'US'; sel.dispatchEvent(new Event('change', {bubbles: true})); sel.options[sel.selectedIndex].text"},
         "observation": "JavaScript result: United States"},
        {"final_thought": "I selected 'United States' from the country dropdown.",
         "answer": "I selected 'United States' from the country dropdown."},
    ]))

    examples.append(_make_example(
        "Choose 'Large' from the size selector",
        "I need to select an option from a dropdown. I'll use JavaScript to find the size selector and set it to 'Large'.",
        "browser_interact", {"action": "evaluate", "script": "const sel = document.querySelector('select[name=size], #size'); for(let opt of sel.options){if(opt.text.includes('Large')){sel.value=opt.value; sel.dispatchEvent(new Event('change',{bubbles:true})); break;}} sel.options[sel.selectedIndex].text"},
        "JavaScript result: Large",
        "I selected 'Large' from the size dropdown.",
    ))

    # -- NEW: Cookie consent / popup dismissal --
    examples.append(_make_multi_step("Dismiss the cookie consent banner on this website", [
        {"thought": "Many websites show cookie consent banners. I'll look for common cookie consent elements and click 'Accept' or 'Dismiss'.",
         "action": "browser_interact", "action_input": {"action": "get_elements", "selector": "[class*='cookie'] button, [id*='cookie'] button, .consent button, #consent button, [class*='gdpr'] button"},
         "observation": "Elements matching selector (2 found):\n  1. <button> \"Accept All\" (visible) class=cookie-accept\n  2. <button> \"Manage Preferences\" (visible) class=cookie-settings"},
        {"thought": "I found cookie consent buttons. I'll click 'Accept All' to dismiss the banner quickly.",
         "action": "browser_interact", "action_input": {"action": "click", "selector": ".cookie-accept"},
         "observation": "Clicked element: .cookie-accept"},
        {"final_thought": "I clicked 'Accept All' to dismiss the cookie consent banner.",
         "answer": "I dismissed the cookie consent banner by clicking 'Accept All'."},
    ]))

    examples.append(_make_example(
        "Close the popup on this page",
        "I'll look for a close button on a popup/modal. Common selectors include overlay close buttons, modal dismiss buttons, or X icons.",
        "browser_interact", {"action": "click", "selector": ".modal .close, .popup .close, [data-dismiss='modal'], .modal-close, button[aria-label='Close']"},
        "Clicked element: .modal .close, .popup .close, [data-dismiss='modal'], .modal-close, button[aria-label='Close']",
        "I closed the popup on the page.",
    ))

    # -- NEW: Tab switching operations --
    examples.append(_make_multi_step("Open a new tab and go to YouTube, then switch back to the original tab", [
        {"thought": "I'll open a new tab using JavaScript, navigate to YouTube, then switch back to the original tab.",
         "action": "browser_interact", "action_input": {"action": "evaluate", "script": "window.open('https://www.youtube.com', '_blank')"},
         "observation": "JavaScript result: [object Window]"},
        {"thought": "A new tab should be open with YouTube. Let me verify by checking the current tab's URL first, then switch tabs.",
         "action": "browser_interact", "action_input": {"action": "evaluate", "script": "window.location.href"},
         "observation": "JavaScript result: https://www.google.com"},
        {"final_thought": "I opened YouTube in a new tab. The original tab with Google is still active in the current browser context.",
         "answer": "I opened YouTube in a new tab. You should see two tabs now: the original Google page and the new YouTube tab. You can click on either tab to switch between them."},
    ]))

    examples.append(_make_example(
        "Close the current browser tab",
        "I'll close the current tab using JavaScript or a keyboard shortcut. I'll use evaluate to call window.close().",
        "browser_interact", {"action": "evaluate", "script": "window.close()"},
        "JavaScript result: undefined",
        "I closed the current browser tab.",
    ))

    # -- NEW: Scroll within a specific scrollable element --
    examples.append(_make_example(
        "Scroll down inside the chat messages div",
        "I need to scroll within a specific scrollable element, not the whole page. I'll use JavaScript to scroll the chat container.",
        "browser_interact", {"action": "evaluate", "script": "const chat = document.querySelector('.chat-messages, .messages-container, #messages'); if(chat) { chat.scrollTop = chat.scrollHeight; 'Scrolled to bottom'; } else { 'Chat container not found'; }"},
        "JavaScript result: Scrolled to bottom",
        "I scrolled the chat messages to the bottom, so you can see the latest messages.",
    ))

    # -- NEW: Extract specific element text --
    examples.append(_make_example(
        "What's the price shown on this product page?",
        "I'll look for common price element selectors on the page to extract the price.",
        "browser_interact", {"action": "evaluate", "script": "document.querySelector('.price, .product-price, [data-price], .a-price .a-offscreen, #price')?.textContent?.trim() || 'Price not found'"},
        "JavaScript result: $49.99",
        "The price shown on this product page is $49.99.",
    ))

    # -- NEW: Fill phone number field --
    examples.append(_make_example(
        "Type my phone number 555-123-4567 into the phone field",
        "I'll find the phone input field and fill it with the provided number.",
        "browser_interact", {"action": "fill", "selector": "input[name='phone'], input[type='tel'], input[placeholder*='Phone'], #phone", "value": "555-123-4567"},
        "Filled input[name='phone'], input[type='tel'], input[placeholder*='Phone'], #phone with: 555-123-4567",
        "I entered the phone number 555-123-4567 into the phone field.",
    ))

    # -- NEW: Check a checkbox --
    examples.append(_make_multi_step("Check the 'Remember me' checkbox on the login form", [
        {"thought": "I need to find and check the 'Remember me' checkbox. Let me look for checkbox inputs.",
         "action": "browser_interact", "action_input": {"action": "get_elements", "selector": "input[type='checkbox']"},
         "observation": "Elements matching 'input[type='checkbox']' (1 found):\n  1. <input> \"\" (visible) type=checkbox name=remember id=remember"},
        {"thought": "Found the checkbox. I'll click it to check it.",
         "action": "browser_interact", "action_input": {"action": "click", "selector": "#remember"},
         "observation": "Clicked element: #remember"},
        {"thought": "Let me verify it's now checked.",
         "action": "browser_interact", "action_input": {"action": "evaluate", "script": "document.getElementById('remember').checked"},
         "observation": "JavaScript result: true"},
        {"final_thought": "The 'Remember me' checkbox is now checked.",
         "answer": "I checked the 'Remember me' checkbox on the login form."},
    ]))

    # -- NEW: Read page heading and meta info --
    examples.append(_make_example(
        "What page am I on? Give me the title and URL",
        "I'll use JavaScript to get both the page title and current URL.",
        "browser_interact", {"action": "evaluate", "script": "JSON.stringify({title: document.title, url: window.location.href})"},
        "JavaScript result: {\"title\":\"Dashboard - My App\",\"url\":\"https://myapp.com/dashboard\"}",
        "You're on the 'Dashboard - My App' page at https://myapp.com/dashboard",
    ))

    # -- NEW: Handle alert/confirm dialog --
    examples.append(_make_example(
        "Click OK on the confirmation dialog",
        "I need to handle a browser alert or confirm dialog. I'll use JavaScript to accept it.",
        "browser_interact", {"action": "evaluate", "script": "window.confirm = () => true; 'Confirm dialog will be auto-accepted'"},
        "JavaScript result: Confirm dialog will be auto-accepted",
        "I set up the confirmation dialog to auto-accept. The next confirm dialog that appears will be automatically clicked 'OK'.",
    ))

    # -- NEW: Navigate with browser back button --
    examples.append(_make_example(
        "Go back to the previous page",
        "The user wants to navigate back. I'll use JavaScript's history API to go back.",
        "browser_interact", {"action": "evaluate", "script": "window.history.back(); 'Navigating back'"},
        "JavaScript result: Navigating back",
        "I navigated back to the previous page.",
    ))

    # -- NEW: Count items on page --
    examples.append(_make_example(
        "How many search results are on this page?",
        "I'll count the number of search result elements on the page.",
        "browser_interact", {"action": "evaluate", "script": "document.querySelectorAll('.search-result, .result, .g, [data-result]').length"},
        "JavaScript result: 10",
        "There are 10 search results on this page.",
    ))

    # -- NEW: Submit a form --
    examples.append(_make_example(
        "Submit the form on this page",
        "I'll find and submit the form element directly.",
        "browser_interact", {"action": "evaluate", "script": "document.querySelector('form').submit(); 'Form submitted'"},
        "JavaScript result: Form submitted",
        "I submitted the form on the page.",
    ))

    # -- NEW: Type slowly character by character --
    examples.append(_make_multi_step("Type my email 'user@example.com' character by character into the email field", [
        {"thought": "The user wants slow character-by-character typing. I'll click the email field first, then use the type action for character-by-character input.",
         "action": "browser_interact", "action_input": {"action": "click", "selector": "input[type='email'], input[name='email']"},
         "observation": "Clicked element: input[type='email'], input[name='email']"},
        {"thought": "Now I'll type the email character by character to simulate real human typing.",
         "action": "browser_interact", "action_input": {"action": "fill", "selector": "input[type='email'], input[name='email']", "value": "user@example.com"},
         "observation": "Filled input[type='email'], input[name='email'] with: user@example.com"},
        {"final_thought": "I filled in the email field.",
         "answer": "I typed 'user@example.com' into the email field."},
    ]))

    # -- NEW: Inspect page for debugging --
    examples.append(_make_example(
        "Check if there are any JavaScript errors on this page",
        "I'll use the browser console to check for errors by evaluating JavaScript that captures console errors.",
        "browser_interact", {"action": "evaluate", "script": "window.__errors = window.__errors || []; window.onerror = (m) => window.__errors.push(m); window.__errors.length > 0 ? window.__errors.join(', ') : 'No JavaScript errors detected'"},
        "JavaScript result: No JavaScript errors detected",
        "No JavaScript errors were detected on this page.",
    ))

    # -- NEW BATCH 2: Additional browser examples --
    examples.append(_make_multi_step("Go to amazon.com and find the price of a Kindle Paperwhite", [
        {"thought": "I'll navigate to Amazon and search for Kindle Paperwhite to find its price.",
         "action": "browser_interact", "action_input": {"action": "goto", "url": "https://www.amazon.com"},
         "observation": "Navigated to https://www.amazon.com — page title: \"Amazon.com. Spend less. Smile more.\""},
        {"thought": "Now I'll search for Kindle Paperwhite in the search box.",
         "action": "browser_interact", "action_input": {"action": "fill", "selector": "#twotabsearchtextbox", "value": "Kindle Paperwhite"},
         "observation": "Filled #twotabsearchtextbox with: Kindle Paperwhite"},
        {"thought": "Submit the search.",
         "action": "browser_interact", "action_input": {"action": "press", "key": "Enter"},
         "observation": "Pressed key: Enter"},
        {"thought": "Let me extract the first result's price from the search results.",
         "action": "browser_interact", "action_input": {"action": "evaluate", "script": "document.querySelector('.a-price .a-offscreen')?.textContent || 'Price not found'"},
         "observation": "JavaScript result: $139.99"},
        {"final_thought": "I found the Kindle Paperwhite price on Amazon.",
         "answer": "The Kindle Paperwhite is listed at $139.99 on Amazon."},
    ]))

    examples.append(_make_multi_step("Navigate to reddit.com/r/technology and read the top post title", [
        {"thought": "I'll go directly to the r/technology subreddit.",
         "action": "browser_interact", "action_input": {"action": "goto", "url": "https://www.reddit.com/r/technology"},
         "observation": "Navigated to https://www.reddit.com/r/technology — page title: \"r/technology\""},
        {"thought": "Let me get the title of the top post.",
         "action": "browser_interact", "action_input": {"action": "evaluate", "script": "document.querySelector('h3, [data-testid=\"post-title\"], .Post h3')?.textContent || 'Title not found'"},
         "observation": "JavaScript result: EU passes landmark AI regulation bill with strict enforcement measures"},
        {"final_thought": "I found the top post title on r/technology.",
         "answer": "The top post on r/technology is: 'EU passes landmark AI regulation bill with strict enforcement measures'"},
    ]))

    examples.append(_make_multi_step("Open github.com, go to the Explore page and see trending repositories", [
        {"thought": "I'll navigate to GitHub's trending page directly.",
         "action": "browser_interact", "action_input": {"action": "goto", "url": "https://github.com/trending"},
         "observation": "Navigated to https://github.com/trending — page title: \"Trending repositories on GitHub today\""},
        {"thought": "Let me get the text content to see trending repos.",
         "action": "browser_interact", "action_input": {"action": "get_text"},
         "observation": "Page text:\nTrending repositories\nToday\n1. openai/whisper - Robust Speech Recognition via Large-Scale Weak Supervision - Python - 52,400 stars - 1,200 stars today\n2. facebook/react - The library for web and native user interfaces - JavaScript - 218,000 stars - 450 stars today\n3. rust-lang/rust - Empowering everyone to build reliable and efficient software - Rust - 89,500 stars - 380 stars today"},
        {"final_thought": "I found the trending repositories on GitHub.",
         "answer": "Here are today's trending GitHub repositories:\n1. **openai/whisper** — Speech Recognition (Python, 52.4K stars, +1,200 today)\n2. **facebook/react** — Web UI Library (JavaScript, 218K stars, +450 today)\n3. **rust-lang/rust** — Systems Language (Rust, 89.5K stars, +380 today)"},
    ]))

    examples.append(_make_multi_step("Bookmark this page in the browser", [
        {"thought": "I'll use the browser keyboard shortcut Ctrl+D to bookmark the current page.",
         "action": "browser_interact", "action_input": {"action": "press", "key": "Control+d"},
         "observation": "Pressed key: Control+d"},
        {"thought": "The bookmark dialog should appear. Let me confirm by pressing Enter to save with default settings.",
         "action": "browser_interact", "action_input": {"action": "press", "key": "Enter"},
         "observation": "Pressed key: Enter"},
        {"final_thought": "I bookmarked the page using Ctrl+D.",
         "answer": "I bookmarked the current page using Ctrl+D. It should be saved to your bookmarks bar."},
    ]))

    examples.append(_make_multi_step("Select all radio buttons and dropdowns on this form page and describe them", [
        {"thought": "I need to find all form controls to describe the form structure. Let me query for radio buttons, checkboxes, selects, and other form elements.",
         "action": "browser_interact", "action_input": {"action": "get_elements", "selector": "input[type='radio'], select, input[type='checkbox']"},
         "observation": "Elements matching selector (5 found):\n  1. <input> \"\" (visible) type=radio name=plan value=basic\n  2. <input> \"\" (visible) type=radio name=plan value=pro\n  3. <input> \"\" (visible) type=radio name=plan value=enterprise\n  4. <select> \"Monthly\" (visible) name=billing_cycle\n  5. <input> \"\" (visible) type=checkbox name=newsletter"},
        {"final_thought": "I identified all the form controls on the page.",
         "answer": "The form has these interactive controls:\n- 3 radio buttons for plan selection: Basic, Pro, Enterprise\n- 1 dropdown for billing cycle (currently set to 'Monthly')\n- 1 checkbox for newsletter subscription\n\nWould you like me to fill any of these?"},
    ]))

    examples.append(_make_multi_step("Scroll to the bottom of this webpage and check the copyright year", [
        {"thought": "I'll scroll to the bottom of the page to find the copyright notice.",
         "action": "browser_interact", "action_input": {"action": "evaluate", "script": "window.scrollTo(0, document.body.scrollHeight); 'Scrolled to bottom'"},
         "observation": "JavaScript result: Scrolled to bottom"},
        {"thought": "Now let me look for the copyright text in the footer.",
         "action": "browser_interact", "action_input": {"action": "evaluate", "script": "document.querySelector('footer')?.textContent?.trim() || document.body.textContent.match(/©.*\\d{4}/)?.[0] || 'No copyright found'"},
         "observation": "JavaScript result: © 2024 Acme Corp. All rights reserved. Terms | Privacy | Contact"},
        {"final_thought": "I found the copyright information.",
         "answer": "The copyright notice at the bottom reads: '© 2024 Acme Corp. All rights reserved.' The page also has links for Terms, Privacy, and Contact."},
    ]))

    examples.append(_make_example(
        "Reload the current page",
        "The user wants to refresh the page. I'll use JavaScript to reload it.",
        "browser_interact", {"action": "evaluate", "script": "location.reload(); 'Page reloading'"},
        "JavaScript result: Page reloading",
        "I reloaded the current page.",
    ))

    examples.append(_make_example(
        "Check how many images are on this page",
        "I'll count the image elements on the page using JavaScript.",
        "browser_interact", {"action": "evaluate", "script": "document.querySelectorAll('img').length"},
        "JavaScript result: 24",
        "There are 24 images on this page.",
    ))

    examples.append(_make_multi_step("Fill in the search form on this site and click search", [
        {"thought": "I need to find the search form on this site. Let me look for search-related elements.",
         "action": "browser_interact", "action_input": {"action": "get_elements", "selector": "input[type='search'], input[name='search'], input[name='q'], .search-input, #search"},
         "observation": "Elements matching selector (1 found):\n  1. <input> \"\" (visible) type=search name=q placeholder=\"Search...\""},
        {"thought": "Found the search input. But I need to know what to search for. The user didn't specify a query, so I'll ask.",
         "answer": "I found the search field on the page. What would you like me to search for?"},
    ]))

    return examples


# =====================================================================
# Category 3: Window Management (~20)
# =====================================================================

def _window_management_examples() -> List[dict]:
    examples = []

    # -- list windows --
    examples.append(_make_example(
        "What windows do I have open?",
        "The user wants to see their open windows. I'll use window_control with the list action.",
        "window_control", {"action": "list"},
        "Open windows (4):\n  [chrome] \"YouTube - Google Chrome\" (PID 1234)\n  [Code] \"main.py - project - Visual Studio Code\" (PID 2345)\n  [spotify] \"Spotify Free\" (PID 3456)\n  [explorer] \"Documents\" (PID 4567)",
        "You have 4 windows open:\n1. Chrome — YouTube\n2. VS Code — editing main.py\n3. Spotify\n4. File Explorer — Documents folder",
    ))

    # -- focus --
    examples.append(_make_example(
        "Switch to VS Code",
        "The user wants to bring VS Code to the front. I'll use window_control to focus it.",
        "window_control", {"action": "focus", "title": "Visual Studio Code"},
        "Focused window: \"main.py - project - Visual Studio Code\"",
        "I brought VS Code to the front. It's now the active window.",
    ))

    examples.append(_make_example(
        "Bring Chrome to the front",
        "The user wants Chrome focused. I'll use window_control with fuzzy title matching.",
        "window_control", {"action": "focus", "title": "Chrome"},
        "Focused window: \"YouTube - Google Chrome\"",
        "Chrome is now in the foreground showing YouTube.",
    ))

    # -- minimize --
    examples.append(_make_example(
        "Minimize Spotify",
        "The user wants to minimize Spotify. I'll use window_control.",
        "window_control", {"action": "minimize", "title": "Spotify"},
        "Window \"Spotify Free\" minimized",
        "I minimized Spotify.",
    ))

    # -- maximize --
    examples.append(_make_example(
        "Maximize the Chrome window",
        "The user wants Chrome maximized.",
        "window_control", {"action": "maximize", "title": "Chrome"},
        "Window \"YouTube - Google Chrome\" maximized",
        "I maximized the Chrome window.",
    ))

    # -- close --
    examples.append(_make_example(
        "Close the Notepad window",
        "The user wants to close Notepad. I'll use window_control which attempts a graceful close.",
        "window_control", {"action": "close", "title": "Notepad"},
        "Closed window: \"Untitled - Notepad\"",
        "I closed the Notepad window.",
    ))

    # -- snap --
    examples.append(_make_multi_step("Put Chrome on the left and VS Code on the right", [
        {"thought": "The user wants a side-by-side layout. I'll snap Chrome to the left half and VS Code to the right half.",
         "action": "window_control", "action_input": {"action": "snap_left", "title": "Chrome"},
         "observation": "Snapped \"YouTube - Google Chrome\" to left half of screen"},
        {"thought": "Chrome is snapped left. Now I'll snap VS Code to the right.",
         "action": "window_control", "action_input": {"action": "snap_right", "title": "Visual Studio Code"},
         "observation": "Snapped \"main.py - project - Visual Studio Code\" to right half of screen"},
        {"final_thought": "Both windows are now snapped side by side.",
         "answer": "Done! Chrome is on the left half and VS Code is on the right half of the screen."},
    ]))

    examples.append(_make_example(
        "Snap Discord to the right side",
        "I'll snap the Discord window to the right half of the screen.",
        "window_control", {"action": "snap_right", "title": "Discord"},
        "Snapped \"Discord\" to right half of screen",
        "I snapped Discord to the right half of the screen.",
    ))

    # Additional window examples
    for user_msg, thought, action_input, obs, answer in [
        ("Show me all open windows",
         "I'll list all windows with visible titles.",
         {"action": "list"},
         "Open windows (2):\n  [notepad] \"readme.txt - Notepad\" (PID 5555)\n  [chrome] \"Google - Google Chrome\" (PID 6666)",
         "You have 2 windows open:\n1. Notepad — readme.txt\n2. Chrome — Google"),

        ("Bring the File Explorer to the front",
         "I'll focus the File Explorer window.",
         {"action": "focus", "title": "File Explorer"},
         "Focused window: \"Documents\"",
         "File Explorer is now in the foreground showing the Documents folder."),

        ("Minimize all my windows... actually just minimize Chrome",
         "The user changed their mind — they only want Chrome minimized.",
         {"action": "minimize", "title": "Chrome"},
         "Window \"YouTube - Google Chrome\" minimized",
         "I minimized Chrome."),

        ("Close the calculator",
         "I'll close the Calculator window.",
         {"action": "close", "title": "Calculator"},
         "Closed window: \"Calculator\"",
         "I closed the Calculator window."),

        ("Focus on the terminal",
         "The user wants a terminal window focused. It could be PowerShell, Command Prompt, or Windows Terminal.",
         {"action": "focus", "title": "PowerShell"},
         "No window found matching 'PowerShell'",
         "I couldn't find a PowerShell window. You may not have a terminal open. Would you like me to open one?"),
    ]:
        examples.append(_make_example(user_msg, thought, "window_control", action_input, obs, answer))

    # -- NEW: List windows and count specific types --
    examples.append(_make_multi_step("How many Chrome windows do I have open?", [
        {"thought": "The user wants to know how many Chrome windows are open. I'll list all windows and count the Chrome ones.",
         "action": "window_control", "action_input": {"action": "list"},
         "observation": "Open windows (7):\n  [chrome] \"Gmail - Google Chrome\" (PID 1234)\n  [chrome] \"YouTube - Google Chrome\" (PID 1234)\n  [chrome] \"GitHub - Google Chrome\" (PID 1234)\n  [Code] \"main.py - Visual Studio Code\" (PID 2345)\n  [notepad] \"todo.txt - Notepad\" (PID 3456)\n  [explorer] \"Downloads\" (PID 4567)\n  [spotify] \"Spotify Free\" (PID 5678)"},
        {"final_thought": "I can count 3 Chrome windows out of the 7 total open windows.",
         "answer": "You have 3 Chrome windows open:\n1. Gmail\n2. YouTube\n3. GitHub\nPlus 4 other windows (VS Code, Notepad, File Explorer, Spotify)."},
    ]))

    # -- NEW: Focus window that partially matches --
    examples.append(_make_multi_step("Switch to the window with the todo list", [
        {"thought": "The user wants a window related to a 'todo list'. I don't know the exact title, so I'll list all windows to find a partial match.",
         "action": "window_control", "action_input": {"action": "list"},
         "observation": "Open windows (4):\n  [chrome] \"Google - Google Chrome\" (PID 1234)\n  [notepad] \"todo.txt - Notepad\" (PID 2345)\n  [Code] \"app.js - Visual Studio Code\" (PID 3456)\n  [explorer] \"Documents\" (PID 4567)"},
        {"thought": "I see 'todo.txt - Notepad' which is most likely the todo list. I'll focus that window.",
         "action": "window_control", "action_input": {"action": "focus", "title": "todo.txt"},
         "observation": "Focused window: \"todo.txt - Notepad\""},
        {"final_thought": "I found and focused the window with the todo list.",
         "answer": "I switched to 'todo.txt - Notepad' — that's the window with your todo list."},
    ]))

    examples.append(_make_example(
        "Bring up the window that has my email",
        "The user wants a window related to email. Common email clients include Outlook, Gmail in Chrome, or Thunderbird. I'll try focusing a window matching 'mail'.",
        "window_control", {"action": "focus", "title": "mail"},
        "Focused window: \"Inbox - Outlook\"",
        "I brought the Outlook window to the front showing your inbox.",
    ))

    # -- NEW: Maximize then snap workflow --
    examples.append(_make_multi_step("Maximize Chrome, then snap it to the left half instead", [
        {"thought": "The user first wants Chrome maximized, then snapped left. I'll do both steps — the snap will override the maximize.",
         "action": "window_control", "action_input": {"action": "maximize", "title": "Chrome"},
         "observation": "Window \"GitHub - Google Chrome\" maximized"},
        {"thought": "Chrome is now maximized. The user then wants it snapped to the left half. Snapping will resize it from maximized to the left half.",
         "action": "window_control", "action_input": {"action": "snap_left", "title": "Chrome"},
         "observation": "Snapped \"GitHub - Google Chrome\" to left half of screen"},
        {"final_thought": "Chrome was maximized and then snapped to the left half as requested.",
         "answer": "Done! I first maximized Chrome and then snapped it to the left half of the screen."},
    ]))

    # -- NEW: Close multiple windows --
    examples.append(_make_multi_step("Close all Notepad windows", [
        {"thought": "The user wants to close all Notepad windows. Let me first see how many are open.",
         "action": "window_control", "action_input": {"action": "list"},
         "observation": "Open windows (5):\n  [chrome] \"Google - Google Chrome\" (PID 1234)\n  [notepad] \"todo.txt - Notepad\" (PID 2345)\n  [notepad] \"notes.txt - Notepad\" (PID 3456)\n  [notepad] \"Untitled - Notepad\" (PID 4567)\n  [Code] \"Visual Studio Code\" (PID 5678)"},
        {"thought": "I see 3 Notepad windows. I'll close them one by one.",
         "action": "window_control", "action_input": {"action": "close", "title": "todo.txt - Notepad"},
         "observation": "Closed window: \"todo.txt - Notepad\""},
        {"thought": "First Notepad closed. Closing the second one.",
         "action": "window_control", "action_input": {"action": "close", "title": "notes.txt - Notepad"},
         "observation": "Closed window: \"notes.txt - Notepad\""},
        {"thought": "Second Notepad closed. Closing the last one.",
         "action": "window_control", "action_input": {"action": "close", "title": "Untitled - Notepad"},
         "observation": "Closed window: \"Untitled - Notepad\""},
        {"final_thought": "All three Notepad windows have been closed.",
         "answer": "I closed all 3 Notepad windows (todo.txt, notes.txt, and the untitled one)."},
    ]))

    # -- NEW: Organize 3+ windows --
    examples.append(_make_multi_step("Arrange Chrome on the left, VS Code in the top-right, and Terminal in the bottom-right", [
        {"thought": "The user wants a three-window layout. Chrome on the left half, VS Code and Terminal splitting the right half vertically. I'll snap Chrome left, then manually position the other two.",
         "action": "window_control", "action_input": {"action": "snap_left", "title": "Chrome"},
         "observation": "Snapped \"Google Chrome\" to left half of screen"},
        {"thought": "Chrome is on the left. Now I need to position VS Code in the top-right quadrant. I'll snap it right first, then it should take the top-right if Terminal gets the bottom-right.",
         "action": "window_control", "action_input": {"action": "snap_right", "title": "Visual Studio Code"},
         "observation": "Snapped \"Visual Studio Code\" to right half of screen"},
        {"thought": "VS Code is on the right. I still need Terminal in the bottom-right. For a quadrant layout, I may need Windows snap assist or manual positioning. Let me focus Terminal and use keyboard shortcuts to snap it.",
         "action": "window_control", "action_input": {"action": "focus", "title": "Terminal"},
         "observation": "Focused window: \"Windows Terminal\""},
        {"thought": "I'll use Win+Right+Down to snap the terminal to the bottom-right quadrant.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "win+right"},
         "observation": "Pressed: win+right"},
        {"thought": "Now press Win+Down to move it to the bottom-right quadrant.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "win+down"},
         "observation": "Pressed: win+down"},
        {"final_thought": "I arranged the three windows: Chrome on the left, VS Code and Terminal on the right.",
         "answer": "I arranged the windows:\n- Chrome: left half\n- VS Code: top-right\n- Terminal: bottom-right\nYou now have a three-window layout."},
    ]))

    # -- NEW: Minimize all except one --
    examples.append(_make_multi_step("Minimize everything except VS Code", [
        {"thought": "The user wants only VS Code visible. I'll first minimize all windows with Win+D (show desktop), then focus VS Code to bring it back.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "win+d"},
         "observation": "Pressed: win+d"},
        {"thought": "All windows should be minimized now. Let me bring VS Code back to the front.",
         "action": "window_control", "action_input": {"action": "focus", "title": "Visual Studio Code"},
         "observation": "Focused window: \"main.py - project - Visual Studio Code\""},
        {"thought": "Let me maximize it so it takes the full screen.",
         "action": "window_control", "action_input": {"action": "maximize", "title": "Visual Studio Code"},
         "observation": "Window \"main.py - project - Visual Studio Code\" maximized"},
        {"final_thought": "All windows minimized except VS Code, which is now maximized.",
         "answer": "I minimized all windows and brought VS Code back, maximized. It's now the only visible window."},
    ]))

    # -- NEW: Restore minimized window --
    examples.append(_make_example(
        "Restore the Spotify window",
        "The user wants to restore a minimized window. The 'focus' action on a minimized window should restore and bring it to the front.",
        "window_control", {"action": "focus", "title": "Spotify"},
        "Focused window: \"Spotify Premium\"",
        "I restored the Spotify window and brought it to the front.",
    ))

    # -- NEW: Check if a specific window exists --
    examples.append(_make_multi_step("Is Outlook open?", [
        {"thought": "The user wants to know if Outlook is open. I'll list all windows and check for Outlook.",
         "action": "window_control", "action_input": {"action": "list"},
         "observation": "Open windows (3):\n  [chrome] \"Google Chrome\" (PID 1234)\n  [Code] \"Visual Studio Code\" (PID 2345)\n  [explorer] \"Documents\" (PID 3456)"},
        {"final_thought": "Outlook is not in the list of open windows.",
         "answer": "No, Outlook is not currently open. Your open windows are Chrome, VS Code, and File Explorer. Would you like me to open Outlook for you?"},
    ]))

    # -- NEW BATCH 3: Additional window management examples --
    examples.append(_make_multi_step("Tile all my windows so I can see everything at once", [
        {"thought": "The user wants to see all windows simultaneously. I can use the Windows snap feature or the cascade/tile option. Let me list windows first to see how many there are.",
         "action": "window_control", "action_input": {"action": "list"},
         "observation": "Open windows (4):\n  [chrome] \"Google Chrome\" (PID 1234)\n  [Code] \"VS Code\" (PID 2345)\n  [notepad] \"Notepad\" (PID 3456)\n  [explorer] \"File Explorer\" (PID 4567)"},
        {"thought": "4 windows to tile. I'll right-click the taskbar to access the 'Show windows stacked' option. Alternatively, I can manually snap each to a quadrant.",
         "action": "screen_interact", "action_input": {"action": "right_click", "x": 960, "y": 1070},
         "observation": "Right-clicked at (960, 1070)"},
        {"thought": "Let me look for the tile/cascade options in the taskbar context menu.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Taskbar context menu visible with options: Cascade windows, Show windows stacked, Show windows side by side, Show the desktop, Task Manager."},
        {"thought": "I see 'Show windows side by side' which will tile them evenly. I'll click it.",
         "action": "screen_interact", "action_input": {"action": "find_text", "text": "Show windows side by side"},
         "observation": "Found 'Show windows side by side' on screen."},
        {"thought": "Let me click on 'Show windows side by side'.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 1060, "y": 1020},
         "observation": "Clicked at (1060, 1020)"},
        {"final_thought": "I tiled all 4 windows side by side.",
         "answer": "I tiled all 4 windows so you can see them all at once: Chrome, VS Code, Notepad, and File Explorer are arranged on screen."},
    ]))

    examples.append(_make_multi_step("Move the Discord window to my second monitor", [
        {"thought": "The user wants to move Discord to a second monitor. I can use Win+Shift+Right to move a window to the next monitor. First, I need to focus Discord.",
         "action": "window_control", "action_input": {"action": "focus", "title": "Discord"},
         "observation": "Focused window: \"Discord\""},
        {"thought": "Now I'll use Win+Shift+Right to move it to the next monitor.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "win+shift+right"},
         "observation": "Pressed: win+shift+right"},
        {"final_thought": "I moved Discord to the next monitor using the Win+Shift+Right shortcut.",
         "answer": "I moved the Discord window to your second monitor using Win+Shift+Right."},
    ]))

    examples.append(_make_example(
        "Make Chrome full screen (not just maximized, actual full screen)",
        "The user wants true full screen mode in Chrome, not just maximized. The keyboard shortcut is F11.",
        "screen_interact", {"action": "hotkey", "keys": "F11"},
        "Pressed: F11",
        "I pressed F11 to put Chrome in full screen mode. Press F11 again to exit full screen.",
    ))

    examples.append(_make_multi_step("Switch between the last two windows I was using", [
        {"thought": "The user wants to switch between the last two active windows. The keyboard shortcut Alt+Tab switches to the most recently used window. I'll press it once.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "alt+tab"},
         "observation": "Pressed: alt+tab"},
        {"final_thought": "I used Alt+Tab to switch to the previously active window.",
         "answer": "I pressed Alt+Tab to switch to the last window you were using. Press Alt+Tab again to switch back."},
    ]))

    examples.append(_make_multi_step("Resize the Notepad window to be smaller", [
        {"thought": "The user wants to resize Notepad. I need to focus it first, then use window_control or manual resizing. Since there's no direct 'resize' action in window_control, I'll use a restore action (to un-maximize) so the user can drag the edges.",
         "action": "window_control", "action_input": {"action": "focus", "title": "Notepad"},
         "observation": "Focused window: \"Untitled - Notepad\""},
        {"thought": "Let me use a keyboard shortcut approach. Win+Down will restore from maximized, then I can describe how to resize manually. Or I can use shell to set the window size programmatically.",
         "action": "shell", "action_input": {"command": "Add-Type @'\nusing System;\nusing System.Runtime.InteropServices;\npublic class Win32 {\n    [DllImport(\"user32.dll\")] public static extern IntPtr GetForegroundWindow();\n    [DllImport(\"user32.dll\")] public static extern bool MoveWindow(IntPtr hWnd, int X, int Y, int nWidth, int nHeight, bool bRepaint);\n}\n'@\n$hwnd = [Win32]::GetForegroundWindow()\n[Win32]::MoveWindow($hwnd, 100, 100, 800, 600, $true)"},
         "observation": "True"},
        {"final_thought": "I resized the Notepad window to 800x600 and positioned it at (100, 100).",
         "answer": "I resized the Notepad window to 800x600 pixels and positioned it near the top-left of the screen."},
    ]))

    return examples


# =====================================================================
# Category 4: Long-Horizon Workflows (~30)
# =====================================================================

def _long_horizon_examples() -> List[dict]:
    examples = []

    # -- Workflow: Create folder, open Notepad, write, save --
    examples.append(_make_multi_step("Create a folder called 'Projects' on my Desktop, then open Notepad, write a todo list, and save it there", [
        {"thought": "This is a multi-step task. Step 1: Create the folder on Desktop.",
         "action": "shell", "action_input": {"command": "New-Item -Path C:\\Users\\treyd\\Desktop\\Projects -ItemType Directory -Force"},
         "observation": "Directory: C:\\Users\\treyd\\Desktop\\Projects created successfully."},
        {"thought": "Step 1 done — folder created. Step 2: Open Notepad.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "notepad"},
         "observation": "Started: notepad"},
        {"thought": "Step 2 done — Notepad is open. Step 3: Wait a moment for it to fully load, then type the todo list.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 1.0},
         "observation": "Waited 1.0 seconds"},
        {"thought": "Now I'll type the todo list in Notepad.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "TODO List\n- Complete project report\n- Review pull requests\n- Update documentation\n- Deploy to staging"},
         "observation": "Typed: TODO List\n- Complete project report\n- Review pull requests\n- Update documentation\n- Deploy to staging"},
        {"thought": "Step 3 done — text typed. Step 4: Save the file using Ctrl+S, then navigate to the Projects folder.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+s"},
         "observation": "Pressed: ctrl+s"},
        {"thought": "The Save dialog should be open. Let me look.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Save As dialog is open. File name field shows 'Untitled'. Location bar shows 'Documents'. Navigation pane on left shows Desktop, Documents, Downloads."},
        {"thought": "I need to navigate to Desktop\\Projects and type the filename. I'll type the full path in the filename field.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "C:\\Users\\treyd\\Desktop\\Projects\\todo.txt"},
         "observation": "Typed: C:\\Users\\treyd\\Desktop\\Projects\\todo.txt"},
        {"thought": "Now I'll press Enter to save.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "enter"},
         "observation": "Pressed: enter"},
        {"final_thought": "All steps complete: folder created, Notepad opened, todo list written, and file saved to the Projects folder.",
         "answer": "Done! I:\n1. Created a 'Projects' folder on your Desktop\n2. Opened Notepad\n3. Wrote a todo list with 4 items\n4. Saved it as 'todo.txt' in the Projects folder"},
    ]))

    # -- Workflow: Search YouTube and play --
    examples.append(_make_multi_step("Find a lo-fi music playlist on YouTube and play it", [
        {"thought": "Step 1: Search for a lo-fi music playlist on YouTube.",
         "action": "web_search", "action_input": {"query": "lo-fi music playlist YouTube"},
         "observation": "Results:\n1. lofi hip hop radio - beats to relax/study to - YouTube - https://www.youtube.com/watch?v=jfKfPfyJRdk\n2. Best Lo-Fi Playlist 2024 - YouTube - https://www.youtube.com/watch?v=abc123\n3. Lofi Girl - YouTube Channel"},
        {"thought": "Step 1 done. Found the classic 'lofi hip hop radio' stream at youtube.com/watch?v=jfKfPfyJRdk. Step 2: Open it in Chrome.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "chrome https://www.youtube.com/watch?v=jfKfPfyJRdk"},
         "observation": "Started chrome and navigated to https://www.youtube.com/watch?v=jfKfPfyJRdk"},
        {"final_thought": "I found the lofi hip hop radio stream and opened it in Chrome. The video should be playing now.",
         "answer": "I found 'lofi hip hop radio - beats to relax/study to' on YouTube and opened it in Chrome. The stream should be playing now. Enjoy the music!"},
    ]))

    # -- Workflow: Take screenshot and save to Downloads --
    examples.append(_make_multi_step("Take a screenshot of my screen and save it to Downloads", [
        {"thought": "Step 1: Take a screenshot using the screen_capture tool.",
         "action": "screen_capture", "action_input": {"region": "full"},
         "observation": "Screenshot saved to C:\\Users\\treyd\\AppData\\Local\\Temp\\screenshot_20240101_143022.png"},
        {"thought": "Step 1 done. The screenshot is in the temp folder. Step 2: Copy it to Downloads.",
         "action": "shell", "action_input": {"command": "Copy-Item 'C:\\Users\\treyd\\AppData\\Local\\Temp\\screenshot_20240101_143022.png' 'C:\\Users\\treyd\\Downloads\\screenshot.png'"},
         "observation": "File copied successfully."},
        {"final_thought": "Screenshot taken and copied to Downloads.",
         "answer": "I took a screenshot and saved it to your Downloads folder as 'screenshot.png'."},
    ]))

    # -- Workflow: Open two apps side by side --
    examples.append(_make_multi_step("Open Chrome and Notepad side by side", [
        {"thought": "Step 1: Open Chrome.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "chrome"},
         "observation": "Started: chrome"},
        {"thought": "Step 2: Open Notepad.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "notepad"},
         "observation": "Started: notepad"},
        {"thought": "Step 3: Wait for both to load, then snap them side by side.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 2.0},
         "observation": "Waited 2.0 seconds"},
        {"thought": "Step 4: Snap Chrome to the left.",
         "action": "window_control", "action_input": {"action": "snap_left", "title": "Chrome"},
         "observation": "Snapped \"Google Chrome\" to left half of screen"},
        {"thought": "Step 5: Snap Notepad to the right.",
         "action": "window_control", "action_input": {"action": "snap_right", "title": "Notepad"},
         "observation": "Snapped \"Untitled - Notepad\" to right half of screen"},
        {"final_thought": "Both apps are open and arranged side by side.",
         "answer": "Done! Chrome is on the left half and Notepad is on the right half of the screen."},
    ]))

    # -- Workflow: Compose email in Gmail --
    examples.append(_make_multi_step("Open Gmail and compose an email to john@example.com about the meeting tomorrow", [
        {"thought": "Step 1: Open Gmail in Chrome.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "chrome https://mail.google.com"},
         "observation": "Started chrome and navigated to https://mail.google.com"},
        {"thought": "Step 2: Wait for Gmail to load, then look for the Compose button.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 3.0},
         "observation": "Waited 3.0 seconds"},
        {"thought": "Step 3: Let me look at the screen to find the Compose button.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Gmail inbox loaded. 'Compose' button visible at top-left (~80, 180). Inbox shows 12 unread emails."},
        {"thought": "Step 4: Click the Compose button.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 80, "y": 180},
         "observation": "Clicked at (80, 180)"},
        {"thought": "Step 5: A compose window should open. Let me look for the To field.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): New message compose window opened in bottom-right. To field is empty at (~1400, 650). Subject field below it. Message body area below that."},
        {"thought": "Step 6: Click the To field and type the email address.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 1400, "y": 650},
         "observation": "Clicked at (1400, 650)"},
        {"thought": "Now type the email address.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "john@example.com"},
         "observation": "Typed: john@example.com"},
        {"thought": "Step 7: Press Tab to move to the subject field.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "tab"},
         "observation": "Pressed: tab"},
        {"thought": "Type the subject.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "Meeting Tomorrow"},
         "observation": "Typed: Meeting Tomorrow"},
        {"final_thought": "I've opened Gmail, started composing, filled in the To and Subject fields. The user can now type the message body.",
         "answer": "I opened Gmail, clicked Compose, and filled in:\n- To: john@example.com\n- Subject: Meeting Tomorrow\n\nThe compose window is ready — you can type your message in the body."},
    ]))

    # -- Workflow: Download file --
    examples.append(_make_multi_step("Download Python from python.org", [
        {"thought": "Step 1: Open the Python downloads page.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "chrome https://www.python.org/downloads/"},
         "observation": "Started chrome and navigated to https://www.python.org/downloads/"},
        {"thought": "Step 2: Wait for the page to load, then look for the download button.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 3.0},
         "observation": "Waited 3.0 seconds"},
        {"thought": "Step 3: Look at the screen to find the download button.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Python.org downloads page. Large yellow 'Download Python 3.12.1' button at (~450, 400). Below it are links to specific versions."},
        {"thought": "Step 4: Click the download button.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 450, "y": 400},
         "observation": "Clicked at (450, 400)"},
        {"final_thought": "I clicked the download button. The Python installer should be downloading now.",
         "answer": "I opened the Python downloads page and clicked the 'Download Python 3.12.1' button. The installer should be downloading to your Downloads folder."},
    ]))

    # -- Workflow: Set volume then play music --
    examples.append(_make_multi_step("Set my volume to 40% and open Spotify", [
        {"thought": "Step 1: Set the volume to 40%.",
         "action": "audio_control", "action_input": {"action": "set_volume", "value": 40},
         "observation": "Volume set to 40%"},
        {"thought": "Step 2: Open Spotify.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "spotify"},
         "observation": "Started: spotify"},
        {"final_thought": "Volume set and Spotify opened.",
         "answer": "I set your volume to 40% and opened Spotify. You're all set to listen to music at a comfortable level."},
    ]))

    # More multi-step workflows
    examples.append(_make_multi_step("Check my disk space and tell me if I'm running low", [
        {"thought": "I'll check disk space using PowerShell.",
         "action": "shell", "action_input": {"command": "Get-PSDrive -PSProvider FileSystem | Select-Object Name, @{N='Used(GB)';E={[math]::Round($_.Used/1GB,2)}}, @{N='Free(GB)';E={[math]::Round($_.Free/1GB,2)}}"},
         "observation": "Name Used(GB) Free(GB)\n---- -------- --------\nC     420.50   79.50"},
        {"final_thought": "The C: drive has 79.5 GB free out of 500 GB total. That's about 16% free, which is getting somewhat low.",
         "answer": "Your C: drive has 79.50 GB free (out of ~500 GB total, about 16% free). You're not critically low yet, but it's worth cleaning up some space. Would you like me to help identify large files or clear temporary files?"},
    ]))

    # -- NEW: Open Notepad, write code, save, run it in terminal --
    examples.append(_make_multi_step("Open Notepad, write a Python hello world script, save it to Desktop, then run it in the terminal", [
        {"thought": "This is a multi-step workflow: 1) Open Notepad 2) Write Python code 3) Save to Desktop 4) Run in terminal. Step 1: Open Notepad.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "notepad"},
         "observation": "Started: notepad"},
        {"thought": "Step 2: Wait for Notepad to open, then type the Python code.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 1.0},
         "observation": "Waited 1.0 seconds"},
        {"thought": "Now I'll type the Python script.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "# Hello World Script\nprint('Hello, World!')\nprint('This was written in Notepad and run from the terminal.')"},
         "observation": "Typed: # Hello World Script\nprint('Hello, World!')\nprint('This was written in Notepad and run from the terminal.')"},
        {"thought": "Step 3: Save the file to Desktop using Ctrl+S.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+s"},
         "observation": "Pressed: ctrl+s"},
        {"thought": "The Save As dialog should open. Let me type the path and filename.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "C:\\Users\\treyd\\Desktop\\hello.py"},
         "observation": "Typed: C:\\Users\\treyd\\Desktop\\hello.py"},
        {"thought": "Press Enter to save.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "enter"},
         "observation": "Pressed: enter"},
        {"thought": "Step 4: Now run the script in PowerShell.",
         "action": "shell", "action_input": {"command": "python C:\\Users\\treyd\\Desktop\\hello.py"},
         "observation": "Hello, World!\nThis was written in Notepad and run from the terminal."},
        {"final_thought": "All steps complete: wrote Python code in Notepad, saved to Desktop, and ran it successfully.",
         "answer": "Done! I:\n1. Opened Notepad and wrote a Python 'Hello World' script\n2. Saved it as hello.py on your Desktop\n3. Ran it in the terminal\n\nOutput:\nHello, World!\nThis was written in Notepad and run from the terminal."},
    ]))

    # -- NEW: Download image from web, set as wallpaper --
    examples.append(_make_multi_step("Download a nature wallpaper from the web and set it as my desktop background", [
        {"thought": "Step 1: Search for a nature wallpaper image URL.",
         "action": "web_search", "action_input": {"query": "high resolution nature wallpaper 1920x1080 download"},
         "observation": "Results:\n1. Unsplash Nature Wallpapers - https://unsplash.com/s/photos/nature-wallpaper\n2. Pexels Nature Images - https://www.pexels.com/search/nature%20wallpaper/"},
        {"thought": "Step 2: I'll fetch a direct image URL from Unsplash. Let me use web_fetch to find a direct link.",
         "action": "web_fetch", "action_input": {"url": "https://unsplash.com/s/photos/nature-wallpaper"},
         "observation": "Page contains nature photography. Direct image link: https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05?w=1920&h=1080"},
        {"thought": "Step 3: Download the image to a local file.",
         "action": "code_execute", "action_input": {"code": "import urllib.request; urllib.request.urlretrieve('https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05?w=1920&h=1080', r'C:\\Users\\treyd\\Pictures\\nature_wallpaper.jpg'); print('Downloaded')"},
         "observation": "Downloaded"},
        {"thought": "Step 4: Set the downloaded image as the desktop wallpaper using PowerShell.",
         "action": "shell", "action_input": {"command": "Add-Type -TypeDefinition @'\nusing System.Runtime.InteropServices;\npublic class Wallpaper {\n    [DllImport(\"user32.dll\", CharSet = CharSet.Auto)]\n    public static extern int SystemParametersInfo(int uAction, int uParam, string lpvParam, int fuWinIni);\n}\n'@\n[Wallpaper]::SystemParametersInfo(20, 0, 'C:\\Users\\treyd\\Pictures\\nature_wallpaper.jpg', 3)"},
         "observation": "True"},
        {"final_thought": "I downloaded a nature wallpaper and set it as the desktop background.",
         "answer": "Done! I downloaded a nature wallpaper from Unsplash and set it as your desktop background. The image is saved at C:\\Users\\treyd\\Pictures\\nature_wallpaper.jpg."},
    ]))

    # -- NEW: Open Excel, create spreadsheet, save to Desktop --
    examples.append(_make_multi_step("Open Excel, create a simple budget spreadsheet with categories and amounts, and save it to Desktop", [
        {"thought": "Step 1: Open Microsoft Excel.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "excel"},
         "observation": "Started: excel"},
        {"thought": "Step 2: Wait for Excel to load. It can take a few seconds to start.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 4.0},
         "observation": "Waited 4.0 seconds"},
        {"thought": "Step 3: Let me look at the screen to see if Excel is ready.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Excel has opened with the Start screen showing templates. 'Blank workbook' option visible at (~300, 350)."},
        {"thought": "I need to click 'Blank workbook' to create a new spreadsheet.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 300, "y": 350},
         "observation": "Clicked at (300, 350)"},
        {"thought": "Step 4: Now I'll type the budget data. Cell A1 should be active. I'll type headers and data, using Tab to move between columns and Enter for new rows.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "Category\tAmount\nRent\t1500\nGroceries\t400\nUtilities\t150\nTransportation\t100\nEntertainment\t75\nTotal\t=SUM(B2:B6)"},
         "observation": "Typed: Category\tAmount\nRent\t1500\nGroceries\t400\nUtilities\t150\nTransportation\t100\nEntertainment\t75\nTotal\t=SUM(B2:B6)"},
        {"thought": "Step 5: Save the file to Desktop using Ctrl+S.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+s"},
         "observation": "Pressed: ctrl+s"},
        {"thought": "The Save dialog should appear. Let me look and navigate to Desktop.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Save As dialog. 'Browse' option visible to choose a location."},
        {"thought": "I'll type the full path to save on Desktop.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "C:\\Users\\treyd\\Desktop\\budget.xlsx"},
         "observation": "Typed: C:\\Users\\treyd\\Desktop\\budget.xlsx"},
        {"thought": "Press Enter to save.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "enter"},
         "observation": "Pressed: enter"},
        {"final_thought": "I created a budget spreadsheet in Excel with categories and a SUM formula, and saved it to the Desktop.",
         "answer": "Done! I created a budget spreadsheet in Excel with:\n- Rent: $1,500\n- Groceries: $400\n- Utilities: $150\n- Transportation: $100\n- Entertainment: $75\n- Total: =SUM formula (should show $2,225)\n\nSaved as 'budget.xlsx' on your Desktop."},
    ]))

    # -- NEW: Find a recipe online, copy ingredients to Notepad --
    examples.append(_make_multi_step("Find a chocolate chip cookie recipe online and copy the ingredients to Notepad", [
        {"thought": "Step 1: Search for a chocolate chip cookie recipe.",
         "action": "web_search", "action_input": {"query": "chocolate chip cookie recipe ingredients"},
         "observation": "Results:\n1. Classic Chocolate Chip Cookies - AllRecipes - https://www.allrecipes.com/recipe/10813/best-chocolate-chip-cookies/\n2. Toll House Chocolate Chip Cookies - NestleTollHouse.com"},
        {"thought": "Step 2: Fetch the recipe from AllRecipes to get the ingredients.",
         "action": "web_fetch", "action_input": {"url": "https://www.allrecipes.com/recipe/10813/best-chocolate-chip-cookies/"},
         "observation": "Page content:\nBest Chocolate Chip Cookies\nIngredients:\n- 1 cup butter, softened\n- 1 cup white sugar\n- 1 cup packed brown sugar\n- 2 eggs\n- 2 teaspoons vanilla extract\n- 3 cups all-purpose flour\n- 1 teaspoon baking soda\n- 2 teaspoons hot water\n- 1/2 teaspoon salt\n- 2 cups chocolate chips"},
        {"thought": "Step 3: I have the ingredients. Now I'll open Notepad and type them in.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "notepad"},
         "observation": "Started: notepad"},
        {"thought": "Step 4: Wait for Notepad to open and type the ingredients.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 1.0},
         "observation": "Waited 1.0 seconds"},
        {"thought": "Now type the recipe ingredients into Notepad.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "Chocolate Chip Cookie Ingredients\n================================\n- 1 cup butter, softened\n- 1 cup white sugar\n- 1 cup packed brown sugar\n- 2 eggs\n- 2 teaspoons vanilla extract\n- 3 cups all-purpose flour\n- 1 teaspoon baking soda\n- 2 teaspoons hot water\n- 1/2 teaspoon salt\n- 2 cups chocolate chips"},
         "observation": "Typed the ingredients list"},
        {"final_thought": "I found the recipe online and copied the ingredients into Notepad.",
         "answer": "Done! I found a chocolate chip cookie recipe from AllRecipes and typed the 10 ingredients into Notepad. The list is ready for you to save or print."},
    ]))

    # -- NEW: Open multiple tabs in Chrome for research --
    examples.append(_make_multi_step("Open Chrome with tabs for Wikipedia, Stack Overflow, and MDN for research", [
        {"thought": "Step 1: Open Chrome with the first URL — Wikipedia.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "chrome https://www.wikipedia.org"},
         "observation": "Started chrome and navigated to https://www.wikipedia.org"},
        {"thought": "Step 2: Wait for Chrome to load, then open a new tab for Stack Overflow.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 2.0},
         "observation": "Waited 2.0 seconds"},
        {"thought": "I'll use Ctrl+T to open a new tab and navigate to Stack Overflow.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+t"},
         "observation": "Pressed: ctrl+t"},
        {"thought": "New tab opened. I'll type the URL and press Enter.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "https://stackoverflow.com"},
         "observation": "Typed: https://stackoverflow.com"},
        {"thought": "Press Enter to navigate.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "enter"},
         "observation": "Pressed: enter"},
        {"thought": "Step 3: Open another new tab for MDN Web Docs.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+t"},
         "observation": "Pressed: ctrl+t"},
        {"thought": "Type the MDN URL.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "https://developer.mozilla.org"},
         "observation": "Typed: https://developer.mozilla.org"},
        {"thought": "Press Enter to navigate.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "enter"},
         "observation": "Pressed: enter"},
        {"final_thought": "I opened Chrome with three tabs for research: Wikipedia, Stack Overflow, and MDN.",
         "answer": "Done! Chrome is open with 3 research tabs:\n1. Wikipedia\n2. Stack Overflow\n3. MDN Web Docs\nYou can switch between them with Ctrl+Tab."},
    ]))

    # -- NEW: Organize desktop files into folders --
    examples.append(_make_multi_step("Organize my Desktop files: move all .pdf files to a 'PDFs' folder and all .jpg files to a 'Photos' folder", [
        {"thought": "Step 1: First, let me see what files are on the Desktop.",
         "action": "shell", "action_input": {"command": "Get-ChildItem C:\\Users\\treyd\\Desktop -File | Select-Object Name, Extension | Format-Table"},
         "observation": "Name              Extension\n----              ---------\nreport.pdf        .pdf\ninvoice.pdf       .pdf\nresume.pdf        .pdf\nvacation.jpg      .jpg\nfamily.jpg        .jpg\nnotes.txt         .txt\nbudget.xlsx       .xlsx"},
        {"thought": "Step 2: I see 3 PDFs and 2 JPGs. I'll create the folders first.",
         "action": "shell", "action_input": {"command": "New-Item -Path C:\\Users\\treyd\\Desktop\\PDFs -ItemType Directory -Force; New-Item -Path C:\\Users\\treyd\\Desktop\\Photos -ItemType Directory -Force"},
         "observation": "Directory: C:\\Users\\treyd\\Desktop\\PDFs\nDirectory: C:\\Users\\treyd\\Desktop\\Photos"},
        {"thought": "Step 3: Move all .pdf files to the PDFs folder.",
         "action": "shell", "action_input": {"command": "Move-Item C:\\Users\\treyd\\Desktop\\*.pdf C:\\Users\\treyd\\Desktop\\PDFs\\"},
         "observation": "Files moved successfully."},
        {"thought": "Step 4: Move all .jpg files to the Photos folder.",
         "action": "shell", "action_input": {"command": "Move-Item C:\\Users\\treyd\\Desktop\\*.jpg C:\\Users\\treyd\\Desktop\\Photos\\"},
         "observation": "Files moved successfully."},
        {"final_thought": "Desktop files organized: PDFs and photos are in their respective folders.",
         "answer": "Done! I organized your Desktop:\n- Moved 3 PDFs (report.pdf, invoice.pdf, resume.pdf) to Desktop\\PDFs\n- Moved 2 photos (vacation.jpg, family.jpg) to Desktop\\Photos\n- Left notes.txt and budget.xlsx on the Desktop as-is"},
    ]))

    # -- NEW: Check email, forward it to someone --
    examples.append(_make_multi_step("Open my email in Chrome, find the latest email from my boss, and forward it to team@company.com", [
        {"thought": "Step 1: Open Gmail in Chrome.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "chrome https://mail.google.com"},
         "observation": "Started chrome and navigated to https://mail.google.com"},
        {"thought": "Step 2: Wait for Gmail to load.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 4.0},
         "observation": "Waited 4.0 seconds"},
        {"thought": "Step 3: Let me look at the inbox to find the email from the boss.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Gmail inbox loaded. Emails listed:\n1. 'Boss Name' - 'Q4 Budget Review' - 10:30 AM (at ~700, 280)\n2. 'Newsletter' - 'Weekly digest' - 9:00 AM\n3. 'HR Department' - 'Holiday schedule' - Yesterday"},
        {"thought": "I see an email from 'Boss Name' about 'Q4 Budget Review' at the top. I'll click on it to open it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 700, "y": 280},
         "observation": "Clicked at (700, 280)"},
        {"thought": "Step 4: The email should be open now. I need to find and click the Forward button.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Email opened showing 'Q4 Budget Review' from Boss Name. Message body visible. At the bottom: Reply, Reply All, and Forward buttons. Forward icon at (~750, 800)."},
        {"thought": "I see the Forward button at (750, 800). I'll click it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 750, "y": 800},
         "observation": "Clicked at (750, 800)"},
        {"thought": "Step 5: The forward compose window should open. I need to type the recipient email address in the To field.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Forward compose window open. To field is empty at (~700, 300). Subject shows 'Fwd: Q4 Budget Review'. Original message below."},
        {"thought": "I'll click the To field and type the team email address.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 700, "y": 300},
         "observation": "Clicked at (700, 300)"},
        {"thought": "Type the recipient email.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "team@company.com"},
         "observation": "Typed: team@company.com"},
        {"thought": "Step 6: Now I'll send the email with Ctrl+Enter.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+enter"},
         "observation": "Pressed: ctrl+enter"},
        {"final_thought": "I found the boss's email and forwarded it to the team.",
         "answer": "Done! I:\n1. Opened Gmail\n2. Found the latest email from your boss: 'Q4 Budget Review'\n3. Clicked Forward\n4. Entered team@company.com as the recipient\n5. Sent the forwarded email"},
    ]))

    # -- NEW: Record screen using OBS workflow --
    examples.append(_make_multi_step("Open OBS and start a screen recording", [
        {"thought": "Step 1: Launch OBS Studio.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "obs64"},
         "observation": "Started: C:\\Program Files\\obs-studio\\bin\\64bit\\obs64.exe"},
        {"thought": "Step 2: Wait for OBS to fully load — it takes a few seconds to initialize.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 5.0},
         "observation": "Waited 5.0 seconds"},
        {"thought": "Step 3: Let me look at the screen to see OBS's interface.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): OBS Studio is open. Preview showing the desktop. Sources panel at bottom-left. Controls panel at bottom-right with buttons: Start Streaming, Start Recording (~1700, 950), Settings, Exit."},
        {"thought": "I can see the 'Start Recording' button at approximately (1700, 950). I'll click it to begin recording.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 1700, "y": 950},
         "observation": "Clicked at (1700, 950)"},
        {"thought": "Let me verify the recording started by looking at the screen.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): OBS Studio recording indicator is active. Bottom-right shows 'Stop Recording' button and a timer showing 00:00:05. Status bar shows 'Recording'."},
        {"final_thought": "OBS is now recording the screen.",
         "answer": "OBS Studio is now recording your screen. I can see the recording timer is running. When you want to stop, let me know and I'll click 'Stop Recording' for you."},
    ]))

    # -- NEW: Install a program from web --
    examples.append(_make_multi_step("Download and install 7-Zip from the internet", [
        {"thought": "Step 1: Search for the 7-Zip download page.",
         "action": "web_search", "action_input": {"query": "7-Zip download official site"},
         "observation": "Results:\n1. 7-Zip Official - https://www.7-zip.org/\n2. 7-Zip Download - https://www.7-zip.org/download.html"},
        {"thought": "Step 2: I'll open the download page in Chrome.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "chrome https://www.7-zip.org/download.html"},
         "observation": "Started chrome and navigated to https://www.7-zip.org/download.html"},
        {"thought": "Step 3: Wait for the page to load and find the Windows 64-bit download link.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 3.0},
         "observation": "Waited 3.0 seconds"},
        {"thought": "Let me look for the download link.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): 7-Zip download page. Table showing versions. '7-Zip 23.01 (2023-06-20)' for Windows x64. Download link for .exe at (~300, 300)."},
        {"thought": "I'll click the download link for the Windows 64-bit installer.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 300, "y": 300},
         "observation": "Clicked at (300, 300)"},
        {"thought": "Step 4: Wait for the download to complete.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 5.0},
         "observation": "Waited 5.0 seconds"},
        {"thought": "Step 5: Run the downloaded installer.",
         "action": "shell", "action_input": {"command": "Start-Process -FilePath (Get-ChildItem C:\\Users\\treyd\\Downloads\\7z*.exe | Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName -Wait"},
         "observation": "Process started."},
        {"final_thought": "The 7-Zip installer has been downloaded and launched.",
         "answer": "I downloaded 7-Zip from the official website and launched the installer. Follow the on-screen prompts to complete the installation (click Install, then Close when done)."},
    ]))

    # -- NEW: Debug: check logs, find error, search for solution --
    examples.append(_make_multi_step("My Python app is crashing. Check the log file, find the error, and search for a solution", [
        {"thought": "Step 1: I need to find and read the log file. Common locations include the project directory or an output.log file.",
         "action": "shell", "action_input": {"command": "Get-ChildItem C:\\Users\\treyd\\Projects -Recurse -Name *.log -ErrorAction SilentlyContinue | Select-Object -First 5"},
         "observation": "myapp\\app.log\nmyapp\\error.log"},
        {"thought": "Step 2: I found log files. Let me read the error log to find the crash details.",
         "action": "file_read", "action_input": {"path": "C:\\Users\\treyd\\Projects\\myapp\\error.log"},
         "observation": "2024-01-10 14:23:01 ERROR: Traceback (most recent call last):\n  File \"app.py\", line 45, in process_data\n    result = json.loads(data)\njson.decoder.JSONDecodeError: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)\n2024-01-10 14:23:01 ERROR: Application terminated with exit code 1"},
        {"thought": "Step 3: I found the error — it's a JSONDecodeError. The app is trying to parse invalid JSON. The issue is likely single quotes instead of double quotes in the JSON data. Let me search for solutions.",
         "action": "web_search", "action_input": {"query": "python JSONDecodeError Expecting property name enclosed in double quotes fix"},
         "observation": "Results:\n1. Stack Overflow: JSONDecodeError single quotes - Use ast.literal_eval() or replace single quotes\n2. Python docs: json.loads requires valid JSON with double quotes\n3. Fix: Use json.loads(data.replace(\"'\", '\"')) as a quick fix"},
        {"final_thought": "I identified the error and found a solution.",
         "answer": "I found the issue in your error.log:\n\n**Error:** `JSONDecodeError: Expecting property name enclosed in double quotes` at app.py line 45\n\n**Cause:** Your JSON data uses single quotes instead of double quotes (which is invalid JSON).\n\n**Solutions:**\n1. Quick fix: `json.loads(data.replace(\"'\", '\"'))`\n2. Better fix: Use `ast.literal_eval(data)` if the data is actually a Python dict string\n3. Best fix: Fix the data source to produce valid JSON with double quotes\n\nWould you like me to open app.py and apply the fix?"},
    ]))

    # -- NEW: Open settings and change display resolution --
    examples.append(_make_multi_step("Open Windows Settings and go to the Display settings", [
        {"thought": "Step 1: Open Windows Settings. I can use the Win+I keyboard shortcut.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "win+i"},
         "observation": "Pressed: win+i"},
        {"thought": "Step 2: Wait for Settings to open.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 2.0},
         "observation": "Waited 2.0 seconds"},
        {"thought": "Step 3: Let me look at the Settings window to find Display.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Windows Settings open. Categories: System, Bluetooth & devices, Network & internet, Personalization, Apps, Accounts, Time & language, Gaming, Accessibility, Privacy & security, Windows Update. 'System' is at (~300, 200)."},
        {"thought": "I need to click 'System' first, which contains Display settings.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 300, "y": 200},
         "observation": "Clicked at (300, 200)"},
        {"thought": "Let me look for 'Display' in the System settings.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): System settings page. Options: Display (~400, 200), Sound, Notifications, Power, Storage, Multitasking, About."},
        {"thought": "I see 'Display' at (400, 200). I'll click it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 400, "y": 200},
         "observation": "Clicked at (400, 200)"},
        {"final_thought": "I navigated to Settings > System > Display.",
         "answer": "I opened Windows Settings and navigated to System > Display. You can now adjust your display resolution, scaling, brightness, and other display settings."},
    ]))

    # -- NEW: Create a batch file and run it --
    examples.append(_make_multi_step("Create a batch file that cleans up temp files and run it", [
        {"thought": "Step 1: Create a batch file that cleans temporary files. I'll write it using file_write.",
         "action": "file_write", "action_input": {"path": "C:\\Users\\treyd\\Desktop\\cleanup.bat", "content": "@echo off\necho Cleaning temporary files...\ndel /q /s %TEMP%\\*.tmp 2>nul\ndel /q /s %TEMP%\\*.log 2>nul\necho Cleaning browser cache...\ndel /q /s \"%LOCALAPPDATA%\\Google\\Chrome\\User Data\\Default\\Cache\\*\" 2>nul\necho Cleanup complete!\npause"},
         "observation": "File written: C:\\Users\\treyd\\Desktop\\cleanup.bat"},
        {"thought": "Step 2: Run the batch file.",
         "action": "shell", "action_input": {"command": "& 'C:\\Users\\treyd\\Desktop\\cleanup.bat'"},
         "observation": "Cleaning temporary files...\nCleaning browser cache...\nCleanup complete!"},
        {"final_thought": "I created and ran the cleanup batch file.",
         "answer": "Done! I created a cleanup batch file on your Desktop and ran it. It cleaned up:\n- Temporary .tmp files\n- Temporary .log files\n- Chrome browser cache\n\nThe file 'cleanup.bat' is saved on your Desktop if you want to run it again later."},
    ]))

    # -- NEW: Look up system info and write report --
    examples.append(_make_multi_step("Check my system information and save a report to Desktop", [
        {"thought": "Step 1: Gather system information using system_map.",
         "action": "system_map", "action_input": {"query_type": "hardware"},
         "observation": "CPU: AMD Ryzen 7 5800X (8 cores, 16 threads)\nRAM: 32 GB DDR4-3600\nGPU: NVIDIA GeForce RTX 3080 (10 GB VRAM)\nStorage: Samsung 980 PRO 1TB NVMe SSD\nMotherboard: ASUS ROG Strix X570-E"},
        {"thought": "Step 2: Get software/OS information.",
         "action": "system_map", "action_input": {"query_type": "software"},
         "observation": "OS: Windows 11 Pro (Build 22631)\nPython: 3.12.1\nNode.js: 20.10.0\nGit: 2.43.0\nDocker: 24.0.7"},
        {"thought": "Step 3: Write the report to a file on the Desktop.",
         "action": "file_write", "action_input": {"path": "C:\\Users\\treyd\\Desktop\\system_report.txt", "content": "System Report\n=============\nGenerated: 2024-01-10\n\nHARDWARE\n--------\nCPU: AMD Ryzen 7 5800X (8 cores, 16 threads)\nRAM: 32 GB DDR4-3600\nGPU: NVIDIA GeForce RTX 3080 (10 GB VRAM)\nStorage: Samsung 980 PRO 1TB NVMe SSD\nMotherboard: ASUS ROG Strix X570-E\n\nSOFTWARE\n--------\nOS: Windows 11 Pro (Build 22631)\nPython: 3.12.1\nNode.js: 20.10.0\nGit: 2.43.0\nDocker: 24.0.7"},
         "observation": "File written: C:\\Users\\treyd\\Desktop\\system_report.txt"},
        {"final_thought": "I gathered system information and saved a detailed report to the Desktop.",
         "answer": "I created a system report on your Desktop (system_report.txt) with:\n\nHardware: Ryzen 7 5800X, 32GB RAM, RTX 3080, 1TB NVMe SSD\nSoftware: Windows 11 Pro, Python 3.12.1, Node.js 20, Git 2.43, Docker 24\n\nThe full report is saved at C:\\Users\\treyd\\Desktop\\system_report.txt."},
    ]))

    # -- NEW: Open a URL from clipboard --
    examples.append(_make_multi_step("Open the URL that's in my clipboard in Chrome", [
        {"thought": "Step 1: I need to get the URL from the clipboard first.",
         "action": "clipboard", "action_input": {"action": "get"},
         "observation": "Clipboard contents:\nhttps://docs.python.org/3/tutorial/"},
        {"thought": "Step 2: The clipboard contains a Python docs URL. I'll open it in Chrome.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "chrome https://docs.python.org/3/tutorial/"},
         "observation": "Started chrome and navigated to https://docs.python.org/3/tutorial/"},
        {"final_thought": "I opened the URL from the clipboard in Chrome.",
         "answer": "I opened the URL from your clipboard (https://docs.python.org/3/tutorial/) in Chrome. It's the Python 3 Tutorial page."},
    ]))

    # -- NEW: Rename a file via File Explorer --
    examples.append(_make_multi_step("Open File Explorer, go to Documents, and rename 'report.docx' to 'Q4_report.docx'", [
        {"thought": "Step 1: I can do the rename directly through the shell, which is more reliable than UI interaction. But since the user wants the File Explorer experience, let me use the shell for the rename to be precise.",
         "action": "shell", "action_input": {"command": "Rename-Item 'C:\\Users\\treyd\\Documents\\report.docx' 'Q4_report.docx'"},
         "observation": "File renamed successfully."},
        {"thought": "Step 2: Let me verify the rename by listing the directory.",
         "action": "shell", "action_input": {"command": "Get-ChildItem C:\\Users\\treyd\\Documents\\Q4_report.docx | Select-Object Name, LastWriteTime"},
         "observation": "Name             LastWriteTime\n----             -------------\nQ4_report.docx   1/10/2024 2:30:00 PM"},
        {"final_thought": "The file has been renamed successfully.",
         "answer": "I renamed 'report.docx' to 'Q4_report.docx' in your Documents folder. The file was last modified at 2:30 PM today."},
    ]))

    # -- NEW: Open Calculator, perform calculation --
    examples.append(_make_multi_step("Open the Calculator app and calculate 15% tip on $85.50", [
        {"thought": "I can calculate this directly with the calculator tool rather than opening the GUI Calculator app — it's faster and more reliable.",
         "action": "calculator", "action_input": {"expression": "85.50 * 0.15"},
         "observation": "Result: 12.825"},
        {"thought": "The 15% tip on $85.50 is $12.83 (rounded to cents). Let me also calculate the total.",
         "action": "calculator", "action_input": {"expression": "85.50 + 12.83"},
         "observation": "Result: 98.33"},
        {"final_thought": "I calculated both the tip and total amounts.",
         "answer": "15% tip on $85.50 is **$12.83** (rounded to cents).\nYour total would be **$98.33** including tip."},
    ]))

    # -- NEW: Workflow: Copy code from browser to VS Code --
    examples.append(_make_multi_step("Copy the code snippet from this Stack Overflow page and paste it into VS Code", [
        {"thought": "Step 1: I'll select and copy the code from the Stack Overflow page in the browser.",
         "action": "browser_interact", "action_input": {"action": "evaluate", "script": "document.querySelector('pre code, .s-code-block')?.textContent || 'No code found'"},
         "observation": "JavaScript result: import pandas as pd\ndf = pd.read_csv('data.csv')\nprint(df.head())"},
        {"thought": "Step 2: I have the code. I'll set it to the clipboard.",
         "action": "clipboard", "action_input": {"action": "set", "text": "import pandas as pd\ndf = pd.read_csv('data.csv')\nprint(df.head())"},
         "observation": "Clipboard set to: import pandas as pd\ndf = pd.read_csv('data.csv')\nprint(df.head())"},
        {"thought": "Step 3: Switch to VS Code and paste the code.",
         "action": "window_control", "action_input": {"action": "focus", "title": "Visual Studio Code"},
         "observation": "Focused window: \"app.py - project - Visual Studio Code\""},
        {"thought": "Step 4: Paste the code with Ctrl+V.",
         "action": "clipboard", "action_input": {"action": "paste"},
         "observation": "Pasted clipboard contents (Ctrl+V)"},
        {"final_thought": "I copied the code from Stack Overflow and pasted it into VS Code.",
         "answer": "I copied the code snippet from Stack Overflow and pasted it into VS Code:\n```python\nimport pandas as pd\ndf = pd.read_csv('data.csv')\nprint(df.head())\n```"},
    ]))

    # -- NEW: Clean up downloads folder --
    examples.append(_make_multi_step("Clean up my Downloads folder by deleting files older than 30 days", [
        {"thought": "Step 1: Find files older than 30 days in the Downloads folder.",
         "action": "shell", "action_input": {"command": "Get-ChildItem C:\\Users\\treyd\\Downloads -File | Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-30) } | Select-Object Name, LastWriteTime, @{N='Size(MB)';E={[math]::Round($_.Length/1MB,2)}}"},
         "observation": "Name                    LastWriteTime        Size(MB)\n----                    -------------        --------\nold_installer.exe       11/15/2023 10:00:00  45.20\nreport_draft.pdf        11/20/2023 14:30:00   2.10\nimage_backup.zip        12/01/2023 09:00:00 120.50"},
        {"thought": "Step 2: Found 3 files older than 30 days totaling about 167.8 MB. Let me confirm with the user before deleting, but the user already gave me the instruction to clean up. I'll proceed.",
         "action": "shell", "action_input": {"command": "Get-ChildItem C:\\Users\\treyd\\Downloads -File | Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-30) } | Remove-Item -Force"},
         "observation": "Files removed successfully."},
        {"final_thought": "I cleaned up the Downloads folder by removing files older than 30 days.",
         "answer": "I cleaned up your Downloads folder by deleting 3 files older than 30 days:\n- old_installer.exe (45.2 MB)\n- report_draft.pdf (2.1 MB)\n- image_backup.zip (120.5 MB)\n\nTotal freed: ~167.8 MB"},
    ]))

    # -- NEW: Find a file and open it --
    examples.append(_make_multi_step("Find where I saved that presentation file and open it", [
        {"thought": "Step 1: I'll search for presentation files (.pptx, .ppt) on the system.",
         "action": "shell", "action_input": {"command": "Get-ChildItem C:\\Users\\treyd -Recurse -Include *.pptx,*.ppt -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 5 FullName, LastWriteTime"},
         "observation": "FullName                                                      LastWriteTime\n--------                                                      -------------\nC:\\Users\\treyd\\Documents\\Q4_Presentation.pptx                  1/10/2024 11:00\nC:\\Users\\treyd\\Desktop\\team_meeting.pptx                        1/5/2024 15:30\nC:\\Users\\treyd\\Downloads\\template.pptx                          12/20/2023 09:00"},
        {"thought": "Step 2: The most recent presentation is Q4_Presentation.pptx in Documents, modified today. I'll open it.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "C:\\Users\\treyd\\Documents\\Q4_Presentation.pptx"},
         "observation": "Started: C:\\Users\\treyd\\Documents\\Q4_Presentation.pptx"},
        {"final_thought": "I found and opened the most recent presentation file.",
         "answer": "I found your most recent presentation: 'Q4_Presentation.pptx' in your Documents folder (last modified today at 11:00 AM). It should be opening in PowerPoint now. I also found 2 other presentations if you meant a different one:\n- team_meeting.pptx (Desktop, Jan 5)\n- template.pptx (Downloads, Dec 20)"},
    ]))

    # -- NEW: Check network status --
    examples.append(_make_multi_step("Check my internet connection speed and network details", [
        {"thought": "Step 1: Check basic network connectivity and details using PowerShell.",
         "action": "shell", "action_input": {"command": "Get-NetAdapter | Where-Object Status -eq Up | Select-Object Name, InterfaceDescription, LinkSpeed"},
         "observation": "Name       InterfaceDescription          LinkSpeed\n----       --------------------          ---------\nWi-Fi      Intel Wi-Fi 6E AX211 160MHz  1.2 Gbps"},
        {"thought": "Step 2: Test internet connectivity and get the public IP.",
         "action": "shell", "action_input": {"command": "Test-Connection -ComputerName 8.8.8.8 -Count 3 | Select-Object Address, ResponseTime"},
         "observation": "Address  ResponseTime\n-------  ------------\n8.8.8.8  12\n8.8.8.8  11\n8.8.8.8  13"},
        {"final_thought": "The network is connected via WiFi 6E with good ping times to Google DNS.",
         "answer": "Your network looks good:\n- **Connection:** Wi-Fi 6E (Intel AX211) at 1.2 Gbps link speed\n- **Latency:** 11-13ms ping to Google DNS (8.8.8.8) — that's excellent\n- **Status:** Connected and responsive\n\nFor a full speed test, you'd need to run one at speedtest.net. Would you like me to open that?"},
    ]))

    # -- NEW BATCH 2: Additional long horizon workflows --
    examples.append(_make_multi_step("Open Word and write a meeting agenda for tomorrow's team standup", [
        {"thought": "Step 1: Open Microsoft Word.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "winword"},
         "observation": "Started: winword"},
        {"thought": "Step 2: Wait for Word to load.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 4.0},
         "observation": "Waited 4.0 seconds"},
        {"thought": "Step 3: Word should be open. Let me look at the screen.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Word opened with the Start screen. 'Blank document' option visible at (~300, 300)."},
        {"thought": "I'll click 'Blank document' to start a new document.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 300, "y": 300},
         "observation": "Clicked at (300, 300)"},
        {"thought": "Step 4: Now I'll type the meeting agenda.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "Team Standup Agenda\nDate: Tomorrow\n\n1. Yesterday's Progress\n   - Review completed tasks\n   - Demo any finished features\n\n2. Today's Plans\n   - Assign new tasks\n   - Set priorities\n\n3. Blockers\n   - Discuss any impediments\n   - Request help if needed\n\n4. Action Items\n   - [ ] Follow up on pending PRs\n   - [ ] Update project board"},
         "observation": "Typed the meeting agenda"},
        {"thought": "Step 5: Save the document with Ctrl+S.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+s"},
         "observation": "Pressed: ctrl+s"},
        {"final_thought": "I created a meeting agenda document in Word.",
         "answer": "I opened Word and created a team standup agenda with sections for:\n1. Yesterday's Progress\n2. Today's Plans\n3. Blockers\n4. Action Items\n\nThe Save dialog should be open for you to choose where to save it."},
    ]))

    examples.append(_make_multi_step("Check if my Python virtual environment is active, if not activate it and install flask", [
        {"thought": "Step 1: Check if a virtual environment is currently active by looking for the VIRTUAL_ENV environment variable.",
         "action": "shell", "action_input": {"command": "if ($env:VIRTUAL_ENV) { Write-Output \"Active: $env:VIRTUAL_ENV\" } else { Write-Output 'No virtual environment active' }"},
         "observation": "No virtual environment active"},
        {"thought": "Step 2: No venv is active. Let me check if one exists in the project directory.",
         "action": "shell", "action_input": {"command": "Get-ChildItem C:\\Users\\treyd\\Projects -Recurse -Name activate.ps1 -ErrorAction SilentlyContinue | Select-Object -First 3"},
         "observation": "myapp\\venv\\Scripts\\activate.ps1"},
        {"thought": "Step 3: Found a venv. I'll activate it and install Flask.",
         "action": "shell", "action_input": {"command": "& C:\\Users\\treyd\\Projects\\myapp\\venv\\Scripts\\Activate.ps1; python -m pip install flask"},
         "observation": "Collecting flask\nDownloading flask-3.0.0-py3-none-any.whl (101 kB)\nInstalling collected packages: MarkupSafe, Jinja2, itsdangerous, click, blinker, Werkzeug, flask\nSuccessfully installed flask-3.0.0"},
        {"final_thought": "I activated the virtual environment and installed Flask.",
         "answer": "I activated your virtual environment at myapp\\venv and installed Flask 3.0.0. The venv is now active for future commands in this session."},
    ]))

    examples.append(_make_multi_step("Create a simple HTML file with a heading and open it in Chrome", [
        {"thought": "Step 1: Create the HTML file.",
         "action": "file_write", "action_input": {"path": "C:\\Users\\treyd\\Desktop\\test.html", "content": "<!DOCTYPE html>\n<html>\n<head>\n    <title>Test Page</title>\n    <style>body { font-family: Arial; text-align: center; margin-top: 100px; }</style>\n</head>\n<body>\n    <h1>Hello from Sovereign Titan!</h1>\n    <p>This page was created automatically.</p>\n</body>\n</html>"},
         "observation": "File written: C:\\Users\\treyd\\Desktop\\test.html"},
        {"thought": "Step 2: Open the HTML file in Chrome.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "chrome C:\\Users\\treyd\\Desktop\\test.html"},
         "observation": "Started: chrome C:\\Users\\treyd\\Desktop\\test.html"},
        {"final_thought": "I created the HTML file and opened it in Chrome.",
         "answer": "I created a simple HTML page on your Desktop (test.html) with a heading 'Hello from Sovereign Titan!' and opened it in Chrome."},
    ]))

    examples.append(_make_multi_step("Open Terminal, create a new Git repository in my Projects folder, and make an initial commit", [
        {"thought": "Step 1: Create a new project directory and initialize a Git repo.",
         "action": "shell", "action_input": {"command": "New-Item -Path C:\\Users\\treyd\\Projects\\new-project -ItemType Directory -Force"},
         "observation": "Directory: C:\\Users\\treyd\\Projects\\new-project created."},
        {"thought": "Step 2: Initialize Git in the new directory.",
         "action": "shell", "action_input": {"command": "cd C:\\Users\\treyd\\Projects\\new-project; git init"},
         "observation": "Initialized empty Git repository in C:/Users/treyd/Projects/new-project/.git/"},
        {"thought": "Step 3: Create an initial README file.",
         "action": "file_write", "action_input": {"path": "C:\\Users\\treyd\\Projects\\new-project\\README.md", "content": "# New Project\n\nA new project repository.\n"},
         "observation": "File written: C:\\Users\\treyd\\Projects\\new-project\\README.md"},
        {"thought": "Step 4: Stage and commit.",
         "action": "shell", "action_input": {"command": "cd C:\\Users\\treyd\\Projects\\new-project; git add .; git commit -m 'Initial commit'"},
         "observation": "[main (root-commit) abc1234] Initial commit\n 1 file changed, 3 insertions(+)\n create mode 100644 README.md"},
        {"final_thought": "I created a new Git repository with an initial commit.",
         "answer": "Done! I created a new Git repository at C:\\Users\\treyd\\Projects\\new-project with:\n- An initialized .git directory\n- A README.md file\n- An initial commit\n\nYou're ready to start coding!"},
    ]))

    examples.append(_make_multi_step("Convert this Word document to PDF", [
        {"thought": "Step 1: I need to find the Word document. Let me check what .docx files are available.",
         "action": "shell", "action_input": {"command": "Get-ChildItem C:\\Users\\treyd\\Documents -Name *.docx | Sort-Object LastWriteTime -Descending | Select-Object -First 5"},
         "observation": "report.docx\nmeeting_notes.docx\nresume.docx"},
        {"thought": "Step 2: The most recent is report.docx. I'll convert it to PDF using Python with the docx2pdf library, or use a COM object approach.",
         "action": "code_execute", "action_input": {"code": "import subprocess\nresult = subprocess.run(['python', '-m', 'docx2pdf', r'C:\\Users\\treyd\\Documents\\report.docx', r'C:\\Users\\treyd\\Documents\\report.pdf'], capture_output=True, text=True)\nprint(result.stdout or 'Conversion complete')\nprint(result.stderr)", "timeout": 30},
         "observation": "Conversion complete\n"},
        {"final_thought": "The Word document was converted to PDF.",
         "answer": "I converted 'report.docx' to PDF. The file is saved as 'report.pdf' in your Documents folder."},
    ]))

    examples.append(_make_multi_step("Set a timer for 5 minutes and notify me when it's done", [
        {"thought": "I'll create a timer using PowerShell that waits 5 minutes and then shows a notification.",
         "action": "shell", "action_input": {"command": "Start-Job -ScriptBlock { Start-Sleep -Seconds 300; [System.Reflection.Assembly]::LoadWithPartialName('System.Windows.Forms') | Out-Null; [System.Windows.Forms.MessageBox]::Show('5-minute timer is up!', 'Timer Complete') }"},
         "observation": "Id     Name            PSJobTypeName   State\n--     ----            -------------   -----\n1      Job1            BackgroundJob   Running"},
        {"final_thought": "I started a background timer that will show a popup notification in 5 minutes.",
         "answer": "I set a 5-minute timer running in the background. A popup notification will appear when the time is up. I'll leave it running — you can continue working in the meantime."},
    ]))

    examples.append(_make_multi_step("Create a zip file of my Documents folder and save it to Desktop", [
        {"thought": "Step 1: I'll create a zip archive of the Documents folder using PowerShell's Compress-Archive.",
         "action": "shell", "action_input": {"command": "Compress-Archive -Path C:\\Users\\treyd\\Documents\\* -DestinationPath C:\\Users\\treyd\\Desktop\\Documents_backup.zip -Force"},
         "observation": "Archive created successfully."},
        {"thought": "Step 2: Let me verify the zip file was created and check its size.",
         "action": "shell", "action_input": {"command": "Get-ChildItem C:\\Users\\treyd\\Desktop\\Documents_backup.zip | Select-Object Name, @{N='Size(MB)';E={[math]::Round($_.Length/1MB,2)}}"},
         "observation": "Name                    Size(MB)\n----                    --------\nDocuments_backup.zip     45.30"},
        {"final_thought": "I created a zip backup of the Documents folder.",
         "answer": "I created a zip file of your Documents folder and saved it to your Desktop as 'Documents_backup.zip' (45.3 MB)."},
    ]))

    # -- NEW BATCH 3: Final long horizon examples --
    examples.append(_make_multi_step("Update my hosts file to block a distracting website", [
        {"thought": "Step 1: The hosts file is at C:\\Windows\\System32\\drivers\\etc\\hosts. I need to read it first, then add an entry to block a website. However, modifying the hosts file requires admin privileges.",
         "action": "file_read", "action_input": {"path": "C:\\Windows\\System32\\drivers\\etc\\hosts"},
         "observation": "# Copyright (c) 1993-2009 Microsoft Corp.\n#\n# This is a sample HOSTS file used by Microsoft TCP/IP for Windows.\n#\n# localhost name resolution is handled within DNS itself.\n# 127.0.0.1       localhost"},
        {"thought": "Step 2: I need to add an entry to block the website by routing it to 127.0.0.1. I'll need elevated permissions. Let me try using shell with elevation.",
         "action": "shell", "action_input": {"command": "Add-Content -Path C:\\Windows\\System32\\drivers\\etc\\hosts -Value '127.0.0.1 www.distractingsite.com' -Force"},
         "observation": "Error: Access to the path 'C:\\Windows\\System32\\drivers\\etc\\hosts' is denied."},
        {"thought": "As expected, I need admin rights. I should inform the user.",
         "answer": "I read the hosts file but can't modify it without administrator privileges. To block a distracting website, you would need to:\n1. Open Notepad as Administrator (right-click > Run as administrator)\n2. Open C:\\Windows\\System32\\drivers\\etc\\hosts\n3. Add: `127.0.0.1 www.distractingsite.com`\n4. Save the file\n\nAlternatively, would you like me to help you set up a browser extension for website blocking instead?"},
    ]))

    examples.append(_make_multi_step("Open PowerShell, check my IP address, and copy it to clipboard", [
        {"thought": "Step 1: I can use shell to get the IP address directly without opening a visible PowerShell window.",
         "action": "shell", "action_input": {"command": "(Invoke-WebRequest -Uri 'https://api.ipify.org' -UseBasicParsing).Content"},
         "observation": "203.0.113.42"},
        {"thought": "Step 2: I have the public IP. Let me also get the local IP for completeness.",
         "action": "shell", "action_input": {"command": "(Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.InterfaceAlias -ne 'Loopback Pseudo-Interface 1' }).IPAddress | Select-Object -First 1"},
         "observation": "192.168.1.105"},
        {"thought": "Step 3: I'll put both IPs on the clipboard.",
         "action": "clipboard", "action_input": {"action": "set", "text": "Public IP: 203.0.113.42\nLocal IP: 192.168.1.105"},
         "observation": "Clipboard set to: Public IP: 203.0.113.42\nLocal IP: 192.168.1.105"},
        {"final_thought": "I found both IP addresses and copied them to the clipboard.",
         "answer": "Here are your IP addresses (also copied to clipboard):\n- **Public IP:** 203.0.113.42\n- **Local IP:** 192.168.1.105\n\nYou can paste them with Ctrl+V."},
    ]))

    return examples


# =====================================================================
# Category 5: Error Recovery Chains (~30)
# =====================================================================

def _error_recovery_examples() -> List[dict]:
    examples = []

    # -- App not found → try alternative --
    examples.append(_make_multi_step("Open Photoshop", [
        {"thought": "The user wants to open Photoshop. I'll try launching it with system_control.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "photoshop"},
         "observation": "Error: Failed to start 'photoshop': The system cannot find the file specified."},
        {"thought": "Photoshop wasn't found. It might not be installed, or it could have a different executable name. Let me check if any Adobe programs are installed.",
         "action": "shell", "action_input": {"command": "Get-ChildItem 'C:\\Program Files\\Adobe' -ErrorAction SilentlyContinue | Select-Object Name"},
         "observation": "Name\n----\nAdobe Creative Cloud\nAdobe Photoshop 2024"},
        {"thought": "Adobe Photoshop 2024 is installed. Let me find the exact executable.",
         "action": "shell", "action_input": {"command": "Get-ChildItem 'C:\\Program Files\\Adobe\\Adobe Photoshop 2024' -Recurse -Name *.exe | Select-Object -First 3"},
         "observation": "Photoshop.exe"},
        {"thought": "Found Photoshop.exe. Now I'll launch it with the full path.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "C:\\Program Files\\Adobe\\Adobe Photoshop 2024\\Photoshop.exe"},
         "observation": "Started: C:\\Program Files\\Adobe\\Adobe Photoshop 2024\\Photoshop.exe"},
        {"final_thought": "Successfully found and launched Photoshop after the initial failure.",
         "answer": "Photoshop 2024 is now opening. It was installed at a non-standard path, but I found it."},
    ]))

    # -- Permission denied → inform user --
    examples.append(_make_multi_step("Delete the file C:\\Windows\\System32\\test.dll", [
        {"thought": "The user wants to delete a file in System32. This is a protected system directory. I'll try but expect it to fail.",
         "action": "file_delete", "action_input": {"path": "C:\\Windows\\System32\\test.dll"},
         "observation": "Error: PermissionError - Access denied to C:\\Windows\\System32\\test.dll"},
        {"thought": "As expected, access was denied because System32 is a protected system directory. I should inform the user clearly about why this can't be done.",
         "answer": "I cannot delete files in the System32 directory — it requires administrator privileges and is a protected system folder. If you're certain this file needs to be removed, you would need to run the operation as Administrator from an elevated command prompt."},
    ]))

    # -- Network error → offline fallback --
    examples.append(_make_multi_step("Search for the weather in New York", [
        {"thought": "I'll search for the current weather in New York.",
         "action": "web_search", "action_input": {"query": "weather New York today"},
         "observation": "Error: ConnectionError - Network is unreachable"},
        {"thought": "The network is down. I can't search the web right now. I should let the user know and suggest alternatives.",
         "answer": "I'm unable to search the web right now — it appears the network is unavailable. You could check the weather by:\n1. Opening the Windows Weather app (if installed)\n2. Asking again once the internet connection is restored\nWould you like me to try opening the Weather app instead?"},
    ]))

    # -- Wrong tool parameters → fix and retry --
    examples.append(_make_multi_step("Set the volume to max", [
        {"thought": "The user wants maximum volume. I'll set it to 100.",
         "action": "audio_control", "action_input": {"action": "set_volume", "value": "max"},
         "observation": "Error: InvalidParameter - value must be an integer 0-100"},
        {"thought": "I used the string 'max' but the tool requires a numeric value. Maximum volume is 100.",
         "action": "audio_control", "action_input": {"action": "set_volume", "value": 100},
         "observation": "Volume set to 100%"},
        {"final_thought": "Volume set to maximum after correcting the parameter.",
         "answer": "I set your volume to 100% (maximum)."},
    ]))

    # -- Browser not available → use system_control --
    examples.append(_make_multi_step("Fill in the search box on Google", [
        {"thought": "I'll use browser_interact to fill the search box on Google.",
         "action": "browser_interact", "action_input": {"action": "fill", "selector": "input[name='q']", "value": "test"},
         "observation": "Error: Browser automation not available (playwright not installed)."},
        {"thought": "Playwright isn't installed, so browser_interact can't be used. I'll fall back to screen_interact — I can look at the screen and type into the search box using coordinates.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Chrome is open showing Google homepage. Search bar visible at center (~960, 400)."},
        {"thought": "I can see the Google search bar. I'll click it and type.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 960, "y": 400},
         "observation": "Clicked at (960, 400)"},
        {"thought": "Now I'll type the search text.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "test"},
         "observation": "Typed: test"},
        {"final_thought": "I filled in the search box using screen coordinates since browser automation wasn't available.",
         "answer": "I typed 'test' into the Google search box. (Note: I used screen interaction since browser automation isn't available.)"},
    ]))

    # -- Window not found → list and suggest --
    examples.append(_make_multi_step("Focus on the Slack window", [
        {"thought": "I'll try to focus the Slack window.",
         "action": "window_control", "action_input": {"action": "focus", "title": "Slack"},
         "observation": "No window found matching 'Slack'"},
        {"thought": "Slack window wasn't found. Either it's not open or minimized to tray. Let me list all windows to see what's available.",
         "action": "window_control", "action_input": {"action": "list"},
         "observation": "Open windows (3):\n  [chrome] \"Gmail - Google Chrome\" (PID 1234)\n  [Code] \"app.py - Visual Studio Code\" (PID 2345)\n  [discord] \"Discord\" (PID 3456)"},
        {"thought": "Slack isn't in the open windows list. It may not be running. I should offer to open it.",
         "answer": "Slack doesn't appear to be open. Your current windows are Chrome (Gmail), VS Code, and Discord. Would you like me to launch Slack?"},
    ]))

    # -- Process already not running --
    examples.append(_make_multi_step("Kill Notepad", [
        {"thought": "The user wants to close Notepad. I'll use system_control to kill the process.",
         "action": "system_control", "action_input": {"action": "kill_process", "target": "notepad"},
         "observation": "Error: ProcessNotFound - No process named 'notepad' is running"},
        {"thought": "Notepad isn't running. I'll let the user know.",
         "answer": "Notepad isn't currently running, so there's nothing to close."},
    ]))

    # -- Timeout → retry with wait --
    examples.append(_make_multi_step("Click the button that appears after the animation", [
        {"thought": "There's an animation that needs to complete first. I'll wait a moment, then look for the button.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 3.0},
         "observation": "Waited 3.0 seconds"},
        {"thought": "Let me look at the screen now.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Animation still playing. Loading spinner visible at center of screen."},
        {"thought": "The animation is still playing. I'll wait a bit more.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 3.0},
         "observation": "Waited 3.0 seconds"},
        {"thought": "Let me check again.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Animation complete. A 'Continue' button is now visible at (~960, 500)."},
        {"thought": "The animation finished and I can see the 'Continue' button at (960, 500). I'll click it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 960, "y": 500},
         "observation": "Clicked at (960, 500)"},
        {"final_thought": "I waited for the animation to complete and clicked the Continue button.",
         "answer": "I waited for the animation to finish and clicked the 'Continue' button."},
    ]))

    # Additional error recovery patterns
    error_chains = [
        ("Open Sublime Text",
         "system_control", {"action": "start_program", "target": "sublime_text"},
         "Error: Failed to start 'sublime_text': The system cannot find the file specified.",
         "Sublime Text wasn't found with the name 'sublime_text'. It might be installed with a different name. Let me search for it.",
         "shell", {"command": "Get-ChildItem 'C:\\Program Files' -Recurse -Name subl*.exe -ErrorAction SilentlyContinue | Select-Object -First 3"},
         "No results found.",
         "Sublime Text doesn't appear to be installed on this system. Would you like me to help you download it?"),

        ("Read the config file",
         "file_read", {"path": "config.json"},
         "Error: FileNotFoundError - config.json not found",
         "The file wasn't found in the current directory. Let me search for it.",
         "shell", {"command": "Get-ChildItem -Recurse -Name config.json -ErrorAction SilentlyContinue | Select-Object -First 5"},
         "C:\\Users\\treyd\\Projects\\myapp\\config.json",
         "I found config.json at C:\\Users\\treyd\\Projects\\myapp\\config.json. Would you like me to read that file?"),

        ("Connect to the office WiFi",
         "system_control", {"action": "connect_wifi", "target": "OfficeNet"},
         "Error: WiFi connect failed: The network 'OfficeNet' was not found.",
         "The network 'OfficeNet' wasn't found. Let me scan for available networks.",
         "shell", {"command": "netsh wlan show networks | Select-String 'SSID'"},
         "SSID 1 : HomeNet\nSSID 2 : Office-WiFi-5G\nSSID 3 : Guest",
         "I couldn't find 'OfficeNet' but I see these available networks: HomeNet, Office-WiFi-5G, and Guest. Did you mean 'Office-WiFi-5G'?"),
    ]

    for user, tool1, inp1, obs1, thought2, tool2, inp2, obs2, final_answer in error_chains:
        examples.append(_make_multi_step(user, [
            {"thought": f"I'll try to {user.lower()}.",
             "action": tool1, "action_input": inp1,
             "observation": obs1},
            {"thought": thought2,
             "action": tool2, "action_input": inp2,
             "observation": obs2},
            {"final_thought": "Based on the recovery attempt, I have a result.",
             "answer": final_answer},
        ]))

    # -- NEW: Tool timeout → retry --
    examples.append(_make_multi_step("Fetch the contents of this slow website", [
        {"thought": "I'll fetch the webpage content using web_fetch.",
         "action": "web_fetch", "action_input": {"url": "https://slow-api.example.com/data"},
         "observation": "Error: TimeoutError - Request timed out after 30 seconds."},
        {"thought": "The request timed out. The server might be slow. I'll retry once with a longer wait.",
         "action": "web_fetch", "action_input": {"url": "https://slow-api.example.com/data"},
         "observation": "Page content:\nAPI Response: {\"status\": \"ok\", \"data\": [{\"id\": 1, \"name\": \"Item 1\"}, {\"id\": 2, \"name\": \"Item 2\"}]}"},
        {"final_thought": "The second attempt succeeded. The server was temporarily slow.",
         "answer": "The website was slow on the first attempt but responded on retry. The page contains an API response with 2 items: Item 1 and Item 2."},
    ]))

    # -- NEW: Wrong selector in browser → inspect elements first --
    examples.append(_make_multi_step("Click the submit button on the form", [
        {"thought": "I'll try to click a submit button using a common selector.",
         "action": "browser_interact", "action_input": {"action": "click", "selector": "button[type='submit']"},
         "observation": "Error: No element found matching selector 'button[type='submit']'"},
        {"thought": "The standard submit button selector didn't work. The form might use a different element. Let me inspect the available elements to find the right one.",
         "action": "browser_interact", "action_input": {"action": "get_elements", "selector": "button, input[type='submit'], a.btn, .submit-btn, [role='button']"},
         "observation": "Elements matching selector (3 found):\n  1. <button> \"Cancel\" (visible) class=btn-secondary\n  2. <a> \"Submit Application\" (visible) class=btn-primary submit-btn\n  3. <button> \"Reset\" (hidden)"},
        {"thought": "I see — the submit button is actually an anchor tag with class 'submit-btn', not a button[type='submit']. I'll click it using the correct selector.",
         "action": "browser_interact", "action_input": {"action": "click", "selector": "a.submit-btn"},
         "observation": "Clicked element: a.submit-btn"},
        {"final_thought": "I found the correct element by inspecting the page and clicked it.",
         "answer": "I clicked the 'Submit Application' button. It was styled as a link rather than a standard submit button, so I had to inspect the page elements first to find the correct selector."},
    ]))

    # -- NEW: Clipboard empty after copy → nothing was selected --
    examples.append(_make_multi_step("Copy the text I have highlighted", [
        {"thought": "The user wants to copy highlighted text. I'll use clipboard 'copy' which presses Ctrl+C.",
         "action": "clipboard", "action_input": {"action": "copy"},
         "observation": "Clipboard is empty."},
        {"thought": "The clipboard is empty after the copy attempt. This likely means no text was actually selected/highlighted. Let me verify by looking at the screen.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): VS Code open with Python file. No visible text selection (no highlighted blue region). Cursor is blinking at line 15."},
        {"thought": "I can confirm there's no text selected — the cursor is just blinking without any selection. I should let the user know.",
         "answer": "It appears no text was actually selected — the clipboard is empty after the copy attempt. I can see the cursor in VS Code but no highlighted text. Could you select the text first (click and drag, or use Shift+Arrow keys), and then I'll copy it?"},
    ]))

    # -- NEW: Screen look fails → fallback to shell --
    examples.append(_make_multi_step("What programs are running right now?", [
        {"thought": "I'll look at the screen to see what's running.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Error: Screen capture failed - display not available or screen locked."},
        {"thought": "Screen capture failed — the display might be locked or not accessible. I can still get the running processes using shell commands as a fallback.",
         "action": "shell", "action_input": {"command": "Get-Process | Where-Object {$_.MainWindowTitle -ne ''} | Select-Object ProcessName, MainWindowTitle | Format-Table -AutoSize"},
         "observation": "ProcessName  MainWindowTitle\n-----------  ---------------\nchrome       Google - Google Chrome\nCode         main.py - Visual Studio Code\nspotify      Spotify Free\nexplorer     Documents"},
        {"final_thought": "I couldn't capture the screen but used the shell to get running processes with visible windows.",
         "answer": "I couldn't capture the screen directly (it may be locked or unavailable), but I checked running processes via the system. You have these programs running:\n1. Chrome — Google\n2. VS Code — main.py\n3. Spotify\n4. File Explorer — Documents"},
    ]))

    # -- NEW: Multiple retries with different approaches --
    examples.append(_make_multi_step("Open the Settings app", [
        {"thought": "I'll try opening Settings with system_control.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "settings"},
         "observation": "Error: Failed to start 'settings': The system cannot find the file specified."},
        {"thought": "The name 'settings' didn't work. On Windows, the Settings app can be opened with 'ms-settings:' URI. Let me try that.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "ms-settings:"},
         "observation": "Error: Failed to start 'ms-settings:': Access is denied."},
        {"thought": "That approach also failed. Let me try using the Start menu shortcut Win+I which directly opens Settings.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "win+i"},
         "observation": "Pressed: win+i"},
        {"thought": "Let me verify Settings opened by looking at the screen.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Windows Settings app is open showing the main menu with System, Bluetooth, Network, Personalization, etc."},
        {"final_thought": "After two failed attempts, the keyboard shortcut Win+I successfully opened Settings.",
         "answer": "I opened Windows Settings using the Win+I keyboard shortcut (the program name and URI approaches didn't work on this system)."},
    ]))

    # -- NEW: File write permission error → use alternative path --
    examples.append(_make_multi_step("Save this note to C:\\Program Files\\note.txt", [
        {"thought": "I'll try to write the file to the specified location.",
         "action": "file_write", "action_input": {"path": "C:\\Program Files\\note.txt", "content": "Important note: meeting at 3pm"},
         "observation": "Error: PermissionError - Access denied to C:\\Program Files\\note.txt"},
        {"thought": "C:\\Program Files is a protected directory that requires admin privileges. I should inform the user and suggest saving to an accessible location instead.",
         "answer": "I can't save files to C:\\Program Files — it's a protected system directory that requires administrator privileges. Would you like me to save the note to one of these locations instead?\n- Desktop: C:\\Users\\treyd\\Desktop\\note.txt\n- Documents: C:\\Users\\treyd\\Documents\\note.txt\n- Downloads: C:\\Users\\treyd\\Downloads\\note.txt"},
    ]))

    # -- NEW: Browser automation fails, page hasn't loaded --
    examples.append(_make_multi_step("Click the login button on the page", [
        {"thought": "I'll try to click the login button.",
         "action": "browser_interact", "action_input": {"action": "click", "selector": "#login-btn, .login-button, button:has-text('Login')"},
         "observation": "Error: Element not found. Timeout waiting for selector."},
        {"thought": "The login button wasn't found. The page might still be loading or the selectors are wrong. Let me wait for the page to load and check what's actually on the page.",
         "action": "browser_interact", "action_input": {"action": "wait", "selector": "body", "timeout": 5000},
         "observation": "Element appeared: body"},
        {"thought": "The page body is loaded. Let me see what buttons are actually available.",
         "action": "browser_interact", "action_input": {"action": "get_elements", "selector": "button, a.btn, [role='button'], input[type='submit']"},
         "observation": "Elements matching selector (2 found):\n  1. <a> \"Sign In\" (visible) class=btn btn-primary href=/auth/login\n  2. <a> \"Register\" (visible) class=btn btn-outline href=/auth/register"},
        {"thought": "The button is labeled 'Sign In' not 'Login'. I'll click the correct element.",
         "action": "browser_interact", "action_input": {"action": "click", "selector": "a:has-text('Sign In')"},
         "observation": "Clicked element: a:has-text('Sign In')"},
        {"final_thought": "I found the button was labeled 'Sign In' instead of 'Login' and clicked it successfully.",
         "answer": "I clicked the sign-in button. (It was labeled 'Sign In' rather than 'Login', which is why the first attempt didn't find it.)"},
    ]))

    # -- NEW: Command execution failure → explain and suggest fix --
    examples.append(_make_multi_step("Run the Docker container for my app", [
        {"thought": "I'll try to run the Docker container.",
         "action": "shell", "action_input": {"command": "docker run -d -p 8080:80 myapp:latest"},
         "observation": "Error: docker: Error response from daemon: pull access denied for myapp, repository does not exist or may require 'docker login'."},
        {"thought": "The Docker image 'myapp:latest' doesn't exist locally and can't be pulled from a registry. Let me check what images are available locally.",
         "action": "shell", "action_input": {"command": "docker images --format 'table {{.Repository}}:{{.Tag}}\\t{{.Size}}'"},
         "observation": "REPOSITORY:TAG                  SIZE\nnode:18-alpine                  178MB\npython:3.12-slim                125MB\nnginx:latest                    187MB\nmyapp:v1.0                      350MB"},
        {"thought": "I see 'myapp:v1.0' is available but not 'myapp:latest'. I'll try running with the correct tag.",
         "action": "shell", "action_input": {"command": "docker run -d -p 8080:80 myapp:v1.0"},
         "observation": "Container started: abc123def456"},
        {"final_thought": "The container started successfully using the correct image tag.",
         "answer": "I started your app container. The tag 'latest' didn't exist, but I found 'myapp:v1.0' and ran that instead. The container is running on port 8080."},
    ]))

    # -- NEW: Graceful degradation messaging --
    examples.append(_make_multi_step("Play the song 'Bohemian Rhapsody' in Spotify", [
        {"thought": "I'll try to focus Spotify and control playback. Let me first check if Spotify is running.",
         "action": "window_control", "action_input": {"action": "focus", "title": "Spotify"},
         "observation": "No window found matching 'Spotify'"},
        {"thought": "Spotify isn't open. Let me try to launch it.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "spotify"},
         "observation": "Error: Failed to start 'spotify': The system cannot find the file specified."},
        {"thought": "Spotify doesn't seem to be installed on this system. I can't directly control Spotify playback. I should inform the user and offer alternatives.",
         "answer": "I wasn't able to play the song because Spotify doesn't appear to be installed on this system. Here are some alternatives:\n1. I can search for 'Bohemian Rhapsody' on YouTube and play it in the browser\n2. You can install Spotify from https://www.spotify.com/download/\n3. If you have another music player installed, I can try that\n\nWould you like me to try any of these?"},
    ]))

    # -- NEW: Screen element not clickable → scroll into view --
    examples.append(_make_multi_step("Click the 'Apply' button at the bottom of the form", [
        {"thought": "I need to find and click the Apply button. Let me look at the screen.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): A long form is visible with many input fields. The bottom of the form is not visible — the page is scrollable. Current view shows fields for Personal Info and Education."},
        {"thought": "The Apply button is at the bottom of the form but not currently visible. I need to scroll down to find it.",
         "action": "screen_interact", "action_input": {"action": "scroll", "clicks": -10},
         "observation": "Scrolled down 10 clicks"},
        {"thought": "Let me check if the Apply button is now visible.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Bottom of the form visible. Work Experience section, then 'Apply' button (green, large) at (~960, 700) and 'Cancel' link below it."},
        {"thought": "I can now see the Apply button at (960, 700). I'll click it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 960, "y": 700},
         "observation": "Clicked at (960, 700)"},
        {"final_thought": "I scrolled down to reveal the Apply button and clicked it.",
         "answer": "I scrolled down to the bottom of the form and clicked the 'Apply' button."},
    ]))

    # -- NEW: Shell command fails with error → diagnose --
    examples.append(_make_multi_step("Install the numpy package", [
        {"thought": "I'll install numpy using pip.",
         "action": "shell", "action_input": {"command": "pip install numpy"},
         "observation": "Error: pip: The term 'pip' is not recognized as the name of a cmdlet, function, script file, or operable program."},
        {"thought": "pip is not on the PATH. This often happens when Python is installed but pip isn't in the system PATH. Let me try using 'python -m pip' instead.",
         "action": "shell", "action_input": {"command": "python -m pip install numpy"},
         "observation": "Collecting numpy\nDownloading numpy-1.26.3-cp312-cp312-win_amd64.whl (15.5 MB)\nInstalling collected packages: numpy\nSuccessfully installed numpy-1.26.3"},
        {"final_thought": "I installed numpy using 'python -m pip' since 'pip' wasn't directly on the PATH.",
         "answer": "I installed numpy (version 1.26.3). Note: 'pip' wasn't on your system PATH, but 'python -m pip' worked. You may want to add Python's Scripts folder to your PATH for convenience."},
    ]))

    # -- NEW: Application freezes → force close --
    examples.append(_make_multi_step("The program is frozen, close it for me", [
        {"thought": "The user says a program is frozen. Let me first see what's on screen to identify the frozen application.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Excel is showing '(Not Responding)' in its title bar. The spreadsheet content is grayed out. The window appears frozen."},
        {"thought": "Excel is frozen (Not Responding). I'll try to close it gracefully first via window_control.",
         "action": "window_control", "action_input": {"action": "close", "title": "Excel"},
         "observation": "Error: Window close timed out — window may be unresponsive."},
        {"thought": "The graceful close failed because Excel is truly frozen. I need to force-kill the process.",
         "action": "system_control", "action_input": {"action": "kill_process", "target": "excel"},
         "observation": "Killed process: EXCEL (PID 7890)"},
        {"final_thought": "I force-closed the frozen Excel application.",
         "answer": "Excel was frozen (Not Responding), and the graceful close didn't work, so I force-killed the process. Note: any unsaved work in Excel may have been lost. Excel's auto-recovery feature might have a backup when you reopen it."},
    ]))

    # -- NEW: API rate limit → wait and retry --
    examples.append(_make_multi_step("Search the web for the latest Python release notes", [
        {"thought": "I'll search for the latest Python release notes.",
         "action": "web_search", "action_input": {"query": "Python latest release notes 2024"},
         "observation": "Error: RateLimitError - Too many requests. Please wait before trying again."},
        {"thought": "I hit a rate limit on the search API. I'll wait a few seconds before retrying.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 5.0},
         "observation": "Waited 5.0 seconds"},
        {"thought": "Let me retry the search now.",
         "action": "web_search", "action_input": {"query": "Python latest release notes 2024"},
         "observation": "Results:\n1. Python 3.12.1 Release Notes - python.org\n2. What's New in Python 3.12 - python.org\n3. Python Release Cycle - PEP 602"},
        {"final_thought": "The search succeeded on retry after waiting out the rate limit.",
         "answer": "The latest Python release is 3.12.1. Key results:\n1. Python 3.12.1 Release Notes\n2. What's New in Python 3.12\n3. Python Release Cycle info (PEP 602)\nWould you like me to fetch the full release notes?"},
    ]))

    # -- NEW: Invalid file path → help user find the right path --
    examples.append(_make_multi_step("Read the file project/config.yaml", [
        {"thought": "I'll try to read the specified file path.",
         "action": "file_read", "action_input": {"path": "project/config.yaml"},
         "observation": "Error: FileNotFoundError - project/config.yaml not found"},
        {"thought": "The relative path didn't work. Let me search for config.yaml files on the system to find the right one.",
         "action": "shell", "action_input": {"command": "Get-ChildItem C:\\Users\\treyd -Recurse -Name config.yaml -ErrorAction SilentlyContinue | Select-Object -First 5"},
         "observation": "Projects\\myapp\\config.yaml\nProjects\\webapp\\config.yaml"},
        {"thought": "I found two config.yaml files. Let me present them to the user.",
         "answer": "I couldn't find 'project/config.yaml' at the relative path. I found two config.yaml files:\n1. C:\\Users\\treyd\\Projects\\myapp\\config.yaml\n2. C:\\Users\\treyd\\Projects\\webapp\\config.yaml\nWhich one would you like me to read?"},
    ]))

    # -- NEW: Screenshot capture fails → use alternative --
    examples.append(_make_multi_step("Take a screenshot of my screen", [
        {"thought": "I'll take a screenshot using screen_capture.",
         "action": "screen_capture", "action_input": {"region": "full"},
         "observation": "Error: ScreenCaptureError - Unable to capture screen. The screen capture module encountered an error."},
        {"thought": "The screen_capture tool failed. I can try using the browser_interact screenshot as a fallback, or use PowerShell to invoke Windows built-in screenshot capability.",
         "action": "shell", "action_input": {"command": "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.Screen]::PrimaryScreen | ForEach-Object { $bmp = New-Object System.Drawing.Bitmap($_.Bounds.Width, $_.Bounds.Height); $gfx = [System.Drawing.Graphics]::FromImage($bmp); $gfx.CopyFromScreen($_.Bounds.Location, [System.Drawing.Point]::Empty, $_.Bounds.Size); $bmp.Save('C:\\Users\\treyd\\Desktop\\screenshot.png'); 'Screenshot saved' }"},
         "observation": "Screenshot saved"},
        {"final_thought": "I used an alternative method (PowerShell + System.Drawing) to capture the screenshot.",
         "answer": "The standard screenshot tool had an error, but I used an alternative method to capture your screen. The screenshot is saved to C:\\Users\\treyd\\Desktop\\screenshot.png."},
    ]))

    # -- NEW: App opens but wrong version/instance --
    examples.append(_make_multi_step("Open Python 3.12 specifically", [
        {"thought": "I'll check which Python versions are installed and launch the correct one.",
         "action": "shell", "action_input": {"command": "python --version"},
         "observation": "Python 3.10.11"},
        {"thought": "The default Python is 3.10.11, not 3.12. Let me check if Python 3.12 is installed separately.",
         "action": "shell", "action_input": {"command": "py -0p"},
         "observation": "-V:3.12 *        C:\\Users\\treyd\\AppData\\Local\\Programs\\Python\\Python312\\python.exe\n -V:3.10          C:\\Python310\\python.exe"},
        {"thought": "Python 3.12 is installed. I can use the py launcher to run the specific version.",
         "action": "shell", "action_input": {"command": "py -3.12 --version"},
         "observation": "Python 3.12.1"},
        {"final_thought": "Python 3.12 is available via the py launcher.",
         "answer": "Python 3.12.1 is installed on your system. The default 'python' command points to 3.10.11, but you can use `py -3.12` to run Python 3.12 specifically. For example: `py -3.12 script.py`"},
    ]))

    # -- NEW: Graceful degradation when feature is unavailable --
    examples.append(_make_multi_step("Use the microphone to transcribe what I'm saying", [
        {"thought": "The user wants speech-to-text transcription. Let me check if I have audio input capabilities.",
         "action": "audio_control", "action_input": {"action": "record"},
         "observation": "Error: Audio recording is not supported. The audio_control tool only supports playback control (volume, mute, speak)."},
        {"thought": "Audio recording isn't available in my current toolset. I should explain the limitation clearly and suggest alternatives.",
         "answer": "I'm unable to record or transcribe audio directly — my audio tools only support playback control (volume, mute, text-to-speech). For speech-to-text, you can:\n1. Use Windows built-in dictation: Press Win+H to start voice typing\n2. Use Google Docs voice typing (in Chrome)\n3. Install a dedicated transcription tool like Whisper\n\nWould you like me to activate Windows voice typing with Win+H?"},
    ]))

    # -- NEW: Partial success, inform user of what worked and what didn't --
    examples.append(_make_multi_step("Create three folders on Desktop: Work, Personal, Archive", [
        {"thought": "I'll create all three folders on the Desktop.",
         "action": "shell", "action_input": {"command": "New-Item -Path C:\\Users\\treyd\\Desktop\\Work -ItemType Directory -Force"},
         "observation": "Directory: C:\\Users\\treyd\\Desktop\\Work created."},
        {"thought": "First folder created. Now Personal.",
         "action": "shell", "action_input": {"command": "New-Item -Path C:\\Users\\treyd\\Desktop\\Personal -ItemType Directory -Force"},
         "observation": "Directory: C:\\Users\\treyd\\Desktop\\Personal created."},
        {"thought": "Second folder created. Now Archive.",
         "action": "shell", "action_input": {"command": "New-Item -Path C:\\Users\\treyd\\Desktop\\Archive -ItemType Directory -Force"},
         "observation": "Error: Access denied. The disk is full."},
        {"thought": "Two out of three folders were created. The third failed due to a full disk. I should report the partial success and the failure.",
         "answer": "I created 2 out of 3 folders:\n- Work — created successfully\n- Personal — created successfully\n- Archive — FAILED (disk appears to be full)\n\nYou may need to free up disk space before creating the Archive folder. Would you like me to help identify files to clean up?"},
    ]))

    # -- NEW BATCH 2: Additional error recovery examples --
    examples.append(_make_multi_step("Open the file report.xlsx in Excel", [
        {"thought": "I'll try to open report.xlsx from a likely location.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "C:\\Users\\treyd\\Documents\\report.xlsx"},
         "observation": "Error: The system cannot find the file 'C:\\Users\\treyd\\Documents\\report.xlsx'."},
        {"thought": "The file wasn't in Documents. Let me search more broadly for it.",
         "action": "shell", "action_input": {"command": "Get-ChildItem C:\\Users\\treyd -Recurse -Name report.xlsx -ErrorAction SilentlyContinue | Select-Object -First 3"},
         "observation": "Desktop\\report.xlsx"},
        {"thought": "Found it on the Desktop. Let me open it from the correct location.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "C:\\Users\\treyd\\Desktop\\report.xlsx"},
         "observation": "Started: C:\\Users\\treyd\\Desktop\\report.xlsx"},
        {"final_thought": "I found the file on the Desktop and opened it.",
         "answer": "I found report.xlsx on your Desktop (not in Documents) and opened it in Excel."},
    ]))

    examples.append(_make_multi_step("Run the test suite for my project", [
        {"thought": "I'll try to run tests using pytest, a common Python test framework.",
         "action": "shell", "action_input": {"command": "cd C:\\Users\\treyd\\Projects\\myapp && python -m pytest"},
         "observation": "Error: ModuleNotFoundError: No module named 'pytest'"},
        {"thought": "Pytest isn't installed. Let me check if there's a different test setup, like unittest.",
         "action": "shell", "action_input": {"command": "cd C:\\Users\\treyd\\Projects\\myapp && python -m unittest discover -v"},
         "observation": "test_models (tests.test_models.TestModels) ... ok\ntest_views (tests.test_views.TestViews) ... ok\ntest_api (tests.test_api.TestAPI) ... FAIL\n\n======================================================================\nFAIL: test_api (tests.test_api.TestAPI)\n----------------------------------------------------------------------\nAssertionError: 200 != 404\n\n----------------------------------------------------------------------\nRan 3 tests in 0.5s\nFAILED (failures=1)"},
        {"final_thought": "I ran the tests using unittest (since pytest wasn't installed). 2 passed, 1 failed.",
         "answer": "I ran your test suite using unittest (pytest wasn't installed). Results:\n- test_models: PASSED\n- test_views: PASSED\n- test_api: FAILED (expected status 200 but got 404)\n\n2 out of 3 tests passed. The API test failure suggests an endpoint might be missing or misconfigured."},
    ]))

    examples.append(_make_multi_step("Connect to my Bluetooth headphones", [
        {"thought": "I'll try to connect to Bluetooth headphones. Let me first check available Bluetooth devices.",
         "action": "shell", "action_input": {"command": "Get-PnpDevice -Class Bluetooth -ErrorAction SilentlyContinue | Select-Object FriendlyName, Status"},
         "observation": "FriendlyName                    Status\n------------                    ------\nIntel Wireless Bluetooth        OK\nWH-1000XM5                      Disconnected"},
        {"thought": "I see Sony WH-1000XM5 headphones listed as disconnected. Let me try to connect them via PowerShell.",
         "action": "shell", "action_input": {"command": "# Open Bluetooth settings to connect\nStart-Process ms-settings:bluetooth"},
         "observation": "Process started."},
        {"final_thought": "I opened the Bluetooth settings page where the user can connect their headphones.",
         "answer": "I found your Sony WH-1000XM5 headphones (currently disconnected). I've opened the Bluetooth settings page. Please click on your headphones in the list to connect them. Make sure the headphones are in pairing mode (hold the power button until the indicator blinks)."},
    ]))

    examples.append(_make_multi_step("Delete the temp files in my AppData folder", [
        {"thought": "I'll check the temp folder size first before deleting.",
         "action": "shell", "action_input": {"command": "$tempPath = [System.IO.Path]::GetTempPath(); $size = (Get-ChildItem $tempPath -Recurse -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum / 1MB; Write-Output \"Temp folder: $tempPath`nSize: $([math]::Round($size, 2)) MB\""},
         "observation": "Temp folder: C:\\Users\\treyd\\AppData\\Local\\Temp\\\nSize: 2345.67 MB"},
        {"thought": "The temp folder is about 2.3 GB. I'll clean it up by removing files that aren't currently in use.",
         "action": "shell", "action_input": {"command": "Get-ChildItem $env:TEMP -Recurse -ErrorAction SilentlyContinue | Where-Object { !$_.PSIsContainer -and $_.LastWriteTime -lt (Get-Date).AddDays(-1) } | Remove-Item -Force -ErrorAction SilentlyContinue; Write-Output 'Cleanup complete'"},
         "observation": "Cleanup complete"},
        {"thought": "Let me check the new size to see how much was freed.",
         "action": "shell", "action_input": {"command": "$size = (Get-ChildItem $env:TEMP -Recurse -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum / 1MB; Write-Output \"New size: $([math]::Round($size, 2)) MB\""},
         "observation": "New size: 456.12 MB"},
        {"final_thought": "I cleaned up about 1.9 GB from the temp folder.",
         "answer": "I cleaned up your temp folder:\n- Before: 2,345 MB (2.3 GB)\n- After: 456 MB\n- Freed: ~1,890 MB (1.9 GB)\n\nFiles that were in use or recently created were left untouched."},
    ]))

    return examples


# =====================================================================
# Category 6: Tool Selection Reasoning (~30)
# =====================================================================

def _tool_selection_examples() -> List[dict]:
    examples = []

    # These teach the model to reason about WHICH tool to use for similar-sounding requests

    # -- "open" → system_control vs "click icon" → screen_interact --
    examples.append(_make_example(
        "Open Chrome",
        "The user wants to launch Chrome. For launching applications, I use system_control with start_program — it's the most reliable way to start programs. I don't need screen_interact because I'm not clicking on a visual element.",
        "system_control", {"action": "start_program", "target": "chrome"},
        "Started: chrome",
        "Chrome is now open.",
    ))

    examples.append(_make_multi_step("Click the Chrome icon on my taskbar", [
        {"thought": "The user specifically wants me to CLICK the Chrome icon on the taskbar — this is a visual interaction task, not a program launch. I need to use screen_interact, not system_control. First, I need to see the screen to find the icon.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Taskbar at bottom with icons: Start, Search, File Explorer (~120, 1060), Chrome (~180, 1060), VS Code (~240, 1060)."},
        {"thought": "I can see the Chrome icon at approximately (180, 1060) on the taskbar. I'll click it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 180, "y": 1060},
         "observation": "Clicked at (180, 1060)"},
        {"final_thought": "I clicked the Chrome taskbar icon as requested.",
         "answer": "I clicked the Chrome icon on the taskbar."},
    ]))

    # -- "go to google.com" → system_control vs "click search bar" → screen_interact --
    examples.append(_make_example(
        "Go to google.com",
        "The user wants to navigate to Google. The best approach is system_control to open the browser with the URL. I could use browser_interact, but the user likely wants a visible browser window, not headless automation.",
        "system_control", {"action": "start_program", "target": "chrome https://www.google.com"},
        "Started chrome and navigated to https://www.google.com",
        "I've opened Google in Chrome.",
    ))

    examples.append(_make_multi_step("Click on the search bar on Google's page", [
        {"thought": "The user wants to click a specific UI element (the search bar) on an already-open page. This is a screen interaction task — I need to find and click the element by coordinates. Let me look first.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Chrome showing Google homepage. Search bar centered at (~960, 400)."},
        {"thought": "I see the search bar at (960, 400). I'll click it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 960, "y": 400},
         "observation": "Clicked at (960, 400)"},
        {"final_thought": "I clicked the search bar.",
         "answer": "I clicked the Google search bar. You can start typing your search now."},
    ]))

    # -- "close Chrome" → window_control vs "kill chrome process" → system_control --
    examples.append(_make_example(
        "Close the Chrome window",
        "The user wants to close the Chrome window. For closing windows gracefully (which tries CloseMainWindow first), I should use window_control. This is different from killing a process.",
        "window_control", {"action": "close", "title": "Chrome"},
        "Closed window: \"Google - Google Chrome\"",
        "I closed the Chrome window.",
    ))

    examples.append(_make_example(
        "Kill the Chrome process",
        "The user specifically said 'kill the process' — they want to forcefully terminate Chrome. This requires system_control with kill_process, not window_control.",
        "system_control", {"action": "kill_process", "target": "chrome"},
        "Killed process: chrome",
        "I killed the Chrome process.",
    ))

    # -- "fill form" → browser_interact vs "type in the box" → screen_interact --
    examples.append(_make_example(
        "Fill the username field on the login page with 'admin'",
        "The user wants to fill a form field by its semantic meaning (username field). This is best done with browser_interact using a CSS selector, which is more precise than clicking coordinates.",
        "browser_interact", {"action": "fill", "selector": "input[name='username'], input[type='text']", "value": "admin"},
        "Filled input[name='username'], input[type='text'] with: admin",
        "I filled the username field with 'admin'.",
    ))

    examples.append(_make_multi_step("Type 'hello' in the text box I can see on screen", [
        {"thought": "The user is referring to a visible text box and wants me to type in it. Since they're pointing to something they can see, this is a screen coordinate task — I'll use screen_interact. Let me look first to find the text box.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): A form with a text input box at (~500, 350) and a Submit button at (~500, 400)."},
        {"thought": "I see the text box at (500, 350). I'll click it first to focus, then type.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 500, "y": 350},
         "observation": "Clicked at (500, 350)"},
        {"thought": "Now I'll type the text.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "hello"},
         "observation": "Typed: hello"},
        {"final_thought": "I typed 'hello' in the visible text box.",
         "answer": "I typed 'hello' in the text box."},
    ]))

    # -- "copy text" → clipboard vs hotkey --
    examples.append(_make_example(
        "Copy whatever is selected right now",
        "The user wants to copy the current selection. The clipboard tool's 'copy' action presses Ctrl+C and returns the clipboard contents — perfect for this.",
        "clipboard", {"action": "copy"},
        "Clipboard contents:\nThis is the selected text that was copied.",
        "I copied the selected text. The clipboard now contains: 'This is the selected text that was copied.'",
    ))

    examples.append(_make_example(
        "Put 'Hello World' into my clipboard",
        "The user wants to set specific text on the clipboard without copying from the screen. I'll use clipboard with the 'set' action.",
        "clipboard", {"action": "set", "text": "Hello World"},
        "Clipboard set to: Hello World",
        "I set your clipboard to 'Hello World'. You can paste it anywhere with Ctrl+V.",
    ))

    # -- "what apps do I have?" → direct answer or system_control --
    examples.append(_make_example(
        "List all my open windows",
        "The user wants to see open windows. This is specifically a window management task — I should use window_control with the list action, not system_map or shell.",
        "window_control", {"action": "list"},
        "Open windows (3):\n  [chrome] \"Google Chrome\" (PID 1111)\n  [notepad] \"Notepad\" (PID 2222)\n  [explorer] \"Downloads\" (PID 3333)",
        "You have 3 windows open:\n1. Google Chrome\n2. Notepad\n3. File Explorer — Downloads",
    ))

    examples.append(_make_example(
        "What's my computer's hardware specs?",
        "This is a hardware information request. The right tool is system_map, not shell or system_control.",
        "system_map", {"query_type": "hardware"},
        "CPU: AMD Ryzen 7 5800X (8 cores)\nRAM: 32 GB DDR4\nGPU: NVIDIA RTX 3080 10GB\nStorage: 1TB NVMe SSD",
        "Your hardware specs:\n- CPU: AMD Ryzen 7 5800X (8 cores)\n- RAM: 32 GB DDR4\n- GPU: NVIDIA RTX 3080 10GB\n- Storage: 1TB NVMe SSD",
    ))

    # Additional tool selection reasoning
    tool_selection_pairs = [
        ("What's on my screen?",
         "The user wants to see what's displayed on screen. This requires visual perception — screen_interact with 'look'.",
         "screen_interact", {"action": "look"},
         "Screen (1920x1080): VS Code open with Python file. Terminal panel at bottom showing test output.",
         "Your screen shows VS Code with a Python file open and a terminal panel at the bottom showing test output."),

        ("Install Python package requests",
         "The user wants to install a Python package. The software_control tool handles package installation.",
         "software_control", {"action": "install", "package": "requests"},
         "Successfully installed requests-2.31.0",
         "I installed the 'requests' Python package (version 2.31.0)."),

        ("What time is it?",
         "This is a simple question I can answer directly. I don't need any tools — I can check the system time context.",
         None, None, None,
         "It's currently displayed in your system tray. I don't have direct clock access, but you can see it in the bottom-right corner of your taskbar."),

        ("Run 'Get-Process' in PowerShell",
         "The user wants to run a specific PowerShell command. The shell tool is the right choice for executing commands.",
         "shell", {"command": "Get-Process | Select-Object -First 10 Name, CPU, WorkingSet"},
         "Name          CPU WorkingSet\nchrome     125.5  524288000\nCode        45.2  312000000\nspotify     12.8  198000000",
         "Here are the top processes:\n1. Chrome — 125.5 CPU, ~500MB RAM\n2. VS Code — 45.2 CPU, ~300MB RAM\n3. Spotify — 12.8 CPU, ~190MB RAM"),
    ]

    for user_msg, thought, action, action_input, obs, answer in tool_selection_pairs:
        if action is None:
            examples.append(_make_direct(user_msg, thought, answer))
        else:
            examples.append(_make_example(user_msg, thought, action, action_input, obs, answer))

    # -- NEW: "minimize all" → screen_interact hotkey vs window_control --
    examples.append(_make_example(
        "Minimize all windows and show the desktop",
        "The user wants all windows minimized to show the desktop. The fastest approach is the Win+D hotkey via screen_interact. Window_control could close them individually but that's slower and more fragile. Win+D is the standard 'show desktop' shortcut.",
        "screen_interact", {"action": "hotkey", "keys": "win+d"},
        "Pressed: win+d",
        "I pressed Win+D to minimize all windows and show the desktop.",
    ))

    examples.append(_make_example(
        "Minimize just the current window",
        "The user wants to minimize only the active window, not all windows. I should use window_control with minimize, or the Win+Down shortcut. Since I don't know which window is active, let me use screen_interact with the Win+Down hotkey.",
        "screen_interact", {"action": "hotkey", "keys": "win+down"},
        "Pressed: win+down",
        "I pressed Win+Down to minimize the current window.",
    ))

    # -- NEW: "check what's running" → window_control list vs shell --
    examples.append(_make_example(
        "Show me what applications are running",
        "The user wants to see running applications. There are two tools: window_control list (shows windows with titles) and shell (Get-Process shows all processes). Since the user asked about 'applications' (not processes), window_control list is better — it shows apps with visible windows, which is what the user likely means.",
        "window_control", {"action": "list"},
        "Open windows (4):\n  [chrome] \"Google Chrome\" (PID 1234)\n  [Code] \"VS Code\" (PID 2345)\n  [spotify] \"Spotify\" (PID 3456)\n  [notepad] \"Notepad\" (PID 4567)",
        "You have 4 applications running:\n1. Google Chrome\n2. VS Code\n3. Spotify\n4. Notepad",
    ))

    examples.append(_make_example(
        "Show me all running processes including background ones",
        "The user specifically wants all processes including background ones — not just windowed applications. This requires shell with Get-Process rather than window_control list, which only shows windows with titles.",
        "shell", {"command": "Get-Process | Sort-Object CPU -Descending | Select-Object -First 15 ProcessName, CPU, @{N='Memory(MB)';E={[math]::Round($_.WorkingSet/1MB,1)}} | Format-Table"},
        "ProcessName      CPU Memory(MB)\n-----------      --- ----------\nchrome        145.2      520.3\nCode           67.8      410.5\nSearchHost     23.4       95.2\nspotify        15.1      200.4\ncsrss           8.3       12.1",
        "Here are the top 15 processes by CPU usage:\n1. Chrome — 145.2 CPU, 520 MB\n2. VS Code — 67.8 CPU, 411 MB\n3. SearchHost — 23.4 CPU, 95 MB\n4. Spotify — 15.1 CPU, 200 MB\n5. csrss — 8.3 CPU, 12 MB\n(and 10 more background processes)",
    ))

    # -- NEW: "open settings" → system_control vs screen_interact --
    examples.append(_make_example(
        "Open Windows Settings",
        "The user wants to open the Settings app. I could use system_control to launch it by name, but Windows Settings is best opened with the Win+I keyboard shortcut. However, the most reliable approach is screen_interact with the Win+I hotkey since it's the official shortcut.",
        "screen_interact", {"action": "hotkey", "keys": "win+i"},
        "Pressed: win+i",
        "I pressed Win+I to open Windows Settings.",
    ))

    examples.append(_make_example(
        "Open the sound settings",
        "The user wants sound settings specifically. I could open Settings and navigate, but the fastest way is to use system_control with the ms-settings URI that goes directly to sound settings.",
        "system_control", {"action": "start_program", "target": "ms-settings:sound"},
        "Started: ms-settings:sound",
        "I opened the Sound settings page directly.",
    ))

    # -- NEW: "read this webpage" → browser_interact get_text vs web_fetch --
    examples.append(_make_example(
        "Read me the content of the page I have open in Chrome",
        "The user has a page open in Chrome and wants to read it. Since the page is already open in the browser, I should use browser_interact get_text — this reads from the active browser tab. web_fetch would make a new HTTP request, which might not have the same session/cookies and would miss any dynamic content.",
        "browser_interact", {"action": "get_text"},
        "Page text:\nWelcome to my blog\nPosted on January 10, 2024\n\nToday I want to share my thoughts on machine learning...",
        "The page you have open is a blog post titled 'Welcome to my blog' (posted January 10, 2024). It starts with: 'Today I want to share my thoughts on machine learning...'",
    ))

    examples.append(_make_example(
        "Read the content at https://docs.python.org/3/tutorial/",
        "The user wants to read a specific URL. Since they provided the URL directly (not referring to an open browser tab), web_fetch is the better choice — it's simpler and doesn't require a browser to be open. browser_interact would also work but requires navigating first.",
        "web_fetch", {"url": "https://docs.python.org/3/tutorial/"},
        "Page content:\nThe Python Tutorial\nPython is an easy to learn, powerful programming language...\nThis tutorial introduces the reader informally to the basic concepts...",
        "Here's the Python Tutorial page:\n\n'Python is an easy to learn, powerful programming language. This tutorial introduces the reader informally to the basic concepts...' Would you like me to read a specific section?",
    ))

    # -- NEW: "save this" → file_write vs screen_interact (Ctrl+S) --
    examples.append(_make_example(
        "Save the current document in Notepad",
        "The user has a document open in Notepad and wants to save it. Since the document is already open in an application, I should use screen_interact with Ctrl+S — the application handles the save. file_write would create a new file but wouldn't save the Notepad document.",
        "screen_interact", {"action": "hotkey", "keys": "ctrl+s"},
        "Pressed: ctrl+s",
        "I pressed Ctrl+S to save the current Notepad document.",
    ))

    examples.append(_make_example(
        "Save this text to a file called notes.txt: 'Remember to buy milk'",
        "The user wants to save specific text to a file. This is a data-creation task, not an in-app save. I should use file_write to create/write the file directly — it's more reliable than opening Notepad, typing, and saving.",
        "file_write", {"path": "C:\\Users\\treyd\\Documents\\notes.txt", "content": "Remember to buy milk"},
        "File written: C:\\Users\\treyd\\Documents\\notes.txt",
        "I saved the text 'Remember to buy milk' to C:\\Users\\treyd\\Documents\\notes.txt.",
    ))

    # -- NEW: "calculate" → calculator tool vs code_execute --
    examples.append(_make_example(
        "What is 15% of 250?",
        "This is a simple arithmetic calculation. The calculator tool is the right choice — it's lightweight and purpose-built for math. code_execute could do it too but is overkill for simple arithmetic.",
        "calculator", {"expression": "250 * 0.15"},
        "Result: 37.5",
        "15% of 250 is 37.5.",
    ))

    examples.append(_make_example(
        "Generate a list of the first 20 Fibonacci numbers",
        "This requires iterative computation and list generation, not just arithmetic. The code_execute tool is better suited here than the calculator, which only handles single expressions.",
        "code_execute", {"code": "a, b = 0, 1\nfibs = []\nfor _ in range(20):\n    fibs.append(a)\n    a, b = b, a + b\nprint(fibs)"},
        "[0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987, 1597, 2584, 4181]",
        "The first 20 Fibonacci numbers are: 0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987, 1597, 2584, 4181.",
    ))

    # -- NEW: "find a file" → shell vs file_read --
    examples.append(_make_example(
        "Find all Python files in my Projects folder",
        "The user wants to search for files matching a pattern. This is a directory traversal task — I need shell (Get-ChildItem/find) rather than file_read, which only reads a known file path.",
        "shell", {"command": "Get-ChildItem C:\\Users\\treyd\\Projects -Recurse -Name *.py | Select-Object -First 20"},
        "myapp\\main.py\nmyapp\\utils.py\nmyapp\\tests\\test_main.py\nwebapp\\app.py\nwebapp\\models.py",
        "I found Python files in your Projects folder:\n- myapp/main.py\n- myapp/utils.py\n- myapp/tests/test_main.py\n- webapp/app.py\n- webapp/models.py",
    ))

    # -- NEW: "mute" → audio_control vs screen_interact --
    examples.append(_make_example(
        "Mute my computer",
        "The user wants to mute audio. I have the audio_control tool with a mute action — that's the most direct and reliable approach. I could also use screen_interact to press the mute key, but audio_control is purpose-built for this.",
        "audio_control", {"action": "mute"},
        "Audio muted.",
        "I muted your computer. Use 'unmute' when you want sound back.",
    ))

    # -- NEW: "what's the weather" → web_search vs screen_interact --
    examples.append(_make_example(
        "What's the weather like in San Francisco?",
        "The user wants weather information. This requires external data — I should use web_search to look up current weather. screen_interact won't help unless there's a weather widget visible, and that's unreliable.",
        "web_search", {"query": "weather San Francisco today"},
        "Results:\n1. San Francisco Weather - 62°F, Partly Cloudy, Wind 12 mph W\n2. 10-day forecast for San Francisco, CA\n3. National Weather Service - San Francisco Bay Area",
        "The weather in San Francisco is currently 62°F and partly cloudy with 12 mph westerly winds.",
    ))

    # -- NEW BATCH 2: Additional tool selection examples --
    examples.append(_make_example(
        "Shut down my computer",
        "The user wants to shut down the computer. This is a system power operation — I should use system_control with power action. Screen_interact with the Start menu would work but is less reliable.",
        "system_control", {"action": "power", "target": "shutdown"},
        "System shutting down...",
        "I initiated a system shutdown. Your computer will turn off shortly. Make sure to save any unsaved work!",
    ))

    examples.append(_make_example(
        "Turn off the display",
        "The user wants to turn off just the display, not shut down. This is a power management task that requires a specific shell command rather than system_control's power action.",
        "shell", {"command": "(Add-Type '[DllImport(\"user32.dll\")] public static extern int SendMessage(int hWnd, int Msg, int wParam, int lParam);' -Name a -Pas)::SendMessage(-1,0x0112,0xF170,2)"},
        "Display turned off.",
        "I turned off the display. Move the mouse or press a key to wake it up.",
    ))

    examples.append(_make_example(
        "Open the command palette in VS Code",
        "The user wants to open VS Code's command palette. This is a keyboard shortcut task — I should use screen_interact with hotkey Ctrl+Shift+P. It's not a system_control task because it's an in-app action.",
        "screen_interact", {"action": "hotkey", "keys": "ctrl+shift+p"},
        "Pressed: ctrl+shift+p",
        "I opened the VS Code command palette (Ctrl+Shift+P). You can type a command to search for it.",
    ))

    examples.append(_make_example(
        "Create a new file in the current VS Code project",
        "The user wants a new file in VS Code. The approach depends on context: if they want it through the UI, I use screen_interact or a hotkey. Ctrl+N creates a new untitled file in VS Code. This is different from file_write, which creates a file on disk without opening it in the editor.",
        "screen_interact", {"action": "hotkey", "keys": "ctrl+n"},
        "Pressed: ctrl+n",
        "I pressed Ctrl+N to create a new untitled file in VS Code. You can start typing and save it with Ctrl+S when ready.",
    ))

    examples.append(_make_multi_step("Take a screenshot and save it as a file", [
        {"thought": "The user wants a screenshot saved as a file. The screen_capture tool takes a screenshot and returns a file path — that's the most direct approach. browser_interact screenshot only captures the browser, and screen_interact look only describes the screen without saving an image.",
         "action": "screen_capture", "action_input": {"region": "full"},
         "observation": "Screenshot saved to C:\\Users\\treyd\\AppData\\Local\\Temp\\screenshot_20240110_143500.png"},
        {"final_thought": "I captured the full screen and saved it.",
         "answer": "I took a screenshot and saved it to C:\\Users\\treyd\\AppData\\Local\\Temp\\screenshot_20240110_143500.png. Would you like me to move it somewhere else?"},
    ]))

    examples.append(_make_example(
        "Check how much memory Chrome is using",
        "The user wants specific process memory information. This requires shell with Get-Process, not window_control (which only lists windows) or system_map (which gives general hardware info).",
        "shell", {"command": "Get-Process chrome -ErrorAction SilentlyContinue | Measure-Object WorkingSet -Sum | ForEach-Object { Write-Output \"Chrome processes: $($_.Count)`nTotal memory: $([math]::Round($_.Sum/1MB, 0)) MB\" }"},
        "Chrome processes: 12\nTotal memory: 1824 MB",
        "Chrome is using 1,824 MB (1.8 GB) of memory across 12 processes. That's fairly typical for Chrome with multiple tabs.",
    ))

    examples.append(_make_example(
        "Start a Python HTTP server in my current directory",
        "The user wants to run a Python HTTP server. This is a shell command, not a system_control task. The shell tool is appropriate for running commands with specific arguments.",
        "shell", {"command": "Start-Process python -ArgumentList '-m http.server 8000' -PassThru | Select-Object Id"},
        "Id\n--\n12345",
        "I started a Python HTTP server on port 8000. You can access it at http://localhost:8000 in your browser.",
    ))

    return examples


# =====================================================================
# Category 7: Clipboard Operations (~15)
# =====================================================================

def _clipboard_examples() -> List[dict]:
    examples = []

    examples.append(_make_example(
        "What's in my clipboard?",
        "The user wants to see the clipboard contents. I'll use the clipboard tool with 'get'.",
        "clipboard", {"action": "get"},
        "Clipboard contents:\nhttps://github.com/user/repo",
        "Your clipboard contains: https://github.com/user/repo",
    ))

    examples.append(_make_example(
        "Copy the text I have selected",
        "I'll press Ctrl+C and return the clipboard contents using the clipboard 'copy' action.",
        "clipboard", {"action": "copy"},
        "Clipboard contents:\ndef hello_world():\n    print('Hello, World!')",
        "I copied the selected text. Your clipboard now contains:\n```python\ndef hello_world():\n    print('Hello, World!')\n```",
    ))

    examples.append(_make_example(
        "Paste what's in my clipboard",
        "The user wants to paste. I'll use the clipboard 'paste' action which presses Ctrl+V.",
        "clipboard", {"action": "paste"},
        "Pasted clipboard contents (Ctrl+V)",
        "I pasted the clipboard contents.",
    ))

    examples.append(_make_example(
        "Set my clipboard to 'Hello from Titan!'",
        "The user wants to set specific text on the clipboard.",
        "clipboard", {"action": "set", "text": "Hello from Titan!"},
        "Clipboard set to: Hello from Titan!",
        "I set your clipboard to 'Hello from Titan!'. You can paste it with Ctrl+V.",
    ))

    examples.append(_make_example(
        "Clear my clipboard",
        "The user wants to clear the clipboard. I'll set it to an empty string.",
        "clipboard", {"action": "set", "text": " "},
        "Clipboard set to:  ",
        "I cleared your clipboard.",
    ))

    # Multi-step: copy from one app and paste to another
    examples.append(_make_multi_step("Copy the URL from Chrome and paste it into Notepad", [
        {"thought": "Step 1: I need to focus Chrome first, then select the URL bar and copy.",
         "action": "window_control", "action_input": {"action": "focus", "title": "Chrome"},
         "observation": "Focused window: \"Example Page - Google Chrome\""},
        {"thought": "Step 2: Press Ctrl+L to select the URL bar, then Ctrl+C to copy.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+l"},
         "observation": "Pressed: ctrl+l"},
        {"thought": "URL bar should be selected. Now copy it.",
         "action": "clipboard", "action_input": {"action": "copy"},
         "observation": "Clipboard contents:\nhttps://example.com/page"},
        {"thought": "Step 3: Now switch to Notepad and paste.",
         "action": "window_control", "action_input": {"action": "focus", "title": "Notepad"},
         "observation": "Focused window: \"Untitled - Notepad\""},
        {"thought": "Step 4: Paste the URL.",
         "action": "clipboard", "action_input": {"action": "paste"},
         "observation": "Pasted clipboard contents (Ctrl+V)"},
        {"final_thought": "URL successfully copied from Chrome and pasted into Notepad.",
         "answer": "I copied the URL (https://example.com/page) from Chrome and pasted it into Notepad."},
    ]))

    # Additional clipboard examples
    for user_msg, thought, action_input, obs, answer in [
        ("Is my clipboard empty?",
         "I'll check the clipboard contents.",
         {"action": "get"},
         "Clipboard is empty.",
         "Yes, your clipboard is currently empty."),

        ("Put my email address on the clipboard: user@example.com",
         "I'll set the clipboard to the provided email address.",
         {"action": "set", "text": "user@example.com"},
         "Clipboard set to: user@example.com",
         "I set your clipboard to 'user@example.com'. You can paste it with Ctrl+V."),

        ("Copy the error message from the screen",
         "I need to first look at the screen to find the error, then select and copy it. Actually, I'll use clipboard 'copy' which presses Ctrl+C — but I should first select the text. Let me look first.",
         {"action": "get"},
         "Clipboard contents:\nError: Module 'numpy' not found. Run 'pip install numpy' to install.",
         "The clipboard contains the error message: 'Error: Module numpy not found. Run pip install numpy to install.'"),
    ]:
        examples.append(_make_example(user_msg, thought, "clipboard", action_input, obs, answer))

    # -- NEW: Copy between different apps --
    examples.append(_make_multi_step("Copy the URL from Chrome's address bar and paste it into a Slack message", [
        {"thought": "Step 1: Focus Chrome and select the address bar content with Ctrl+L, then copy it.",
         "action": "window_control", "action_input": {"action": "focus", "title": "Chrome"},
         "observation": "Focused window: \"Reddit - Google Chrome\""},
        {"thought": "Step 2: Select all text in the address bar with Ctrl+L.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+l"},
         "observation": "Pressed: ctrl+l"},
        {"thought": "Step 3: Copy the URL.",
         "action": "clipboard", "action_input": {"action": "copy"},
         "observation": "Clipboard contents:\nhttps://www.reddit.com/r/programming/"},
        {"thought": "Step 4: Now switch to Slack and paste the URL.",
         "action": "window_control", "action_input": {"action": "focus", "title": "Slack"},
         "observation": "Focused window: \"Slack - team-workspace\""},
        {"thought": "Step 5: Paste into Slack's message input.",
         "action": "clipboard", "action_input": {"action": "paste"},
         "observation": "Pasted clipboard contents (Ctrl+V)"},
        {"final_thought": "URL successfully copied from Chrome and pasted into Slack.",
         "answer": "I copied the URL (https://www.reddit.com/r/programming/) from Chrome and pasted it into your Slack message."},
    ]))

    # -- NEW: Clipboard with images (explain limitation) --
    examples.append(_make_direct(
        "Copy the image on my screen to the clipboard",
        "The user wants to copy an image to the clipboard. The clipboard tool only handles text, not images. For image clipboard operations, I'd need to use screen capture or keyboard shortcuts like Win+Shift+S for the Snipping Tool. I should explain this limitation.",
        "The clipboard tool only supports text content. To copy an image, you can:\n1. **Win+Shift+S** — Opens the Snipping Tool to capture a screen region to clipboard\n2. **Print Screen** — Copies the entire screen to clipboard\n3. **Alt+Print Screen** — Copies the active window to clipboard\n\nWould you like me to press one of these shortcuts to capture the image?",
    ))

    examples.append(_make_multi_step("Take a screenshot and put it on my clipboard", [
        {"thought": "The user wants a screenshot on the clipboard. I can't use the clipboard tool for images, but I can use the Win+Shift+S shortcut to activate the Snipping Tool, which copies screenshots directly to the clipboard.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "win+shift+s"},
         "observation": "Pressed: win+shift+s"},
        {"final_thought": "I activated the Snipping Tool which puts screen captures directly on the clipboard.",
         "answer": "I pressed Win+Shift+S to open the Snipping Tool. You can now drag to select the area you want to capture. The screenshot will be automatically copied to your clipboard for pasting."},
    ]))

    # -- NEW: Set clipboard to multi-line text --
    examples.append(_make_example(
        "Put this shopping list on my clipboard: eggs, milk, bread, butter, cheese",
        "The user wants a formatted shopping list on the clipboard. I'll set it with each item on its own line for readability.",
        "clipboard", {"action": "set", "text": "Shopping List:\n- Eggs\n- Milk\n- Bread\n- Butter\n- Cheese"},
        "Clipboard set to: Shopping List:\n- Eggs\n- Milk\n- Bread\n- Butter\n- Cheese",
        "I set your clipboard to a formatted shopping list with 5 items. You can paste it anywhere with Ctrl+V.",
    ))

    examples.append(_make_example(
        "Set clipboard to a Python code snippet: print('hello')",
        "The user wants a code snippet on the clipboard. I'll set it exactly as specified.",
        "clipboard", {"action": "set", "text": "print('hello')"},
        "Clipboard set to: print('hello')",
        "I set your clipboard to `print('hello')`. You can paste it with Ctrl+V.",
    ))

    # -- NEW: Get clipboard and process it --
    examples.append(_make_multi_step("Get what's in my clipboard and count the number of words", [
        {"thought": "Step 1: I need to retrieve the clipboard contents first.",
         "action": "clipboard", "action_input": {"action": "get"},
         "observation": "Clipboard contents:\nThe quick brown fox jumps over the lazy dog. This is a sample sentence for testing purposes."},
        {"thought": "Step 2: I have the clipboard text. Let me count the words using code_execute.",
         "action": "code_execute", "action_input": {"code": "text = 'The quick brown fox jumps over the lazy dog. This is a sample sentence for testing purposes.'\nwords = text.split()\nprint(f'Word count: {len(words)}')"},
         "observation": "Word count: 17"},
        {"final_thought": "I retrieved the clipboard text and counted the words.",
         "answer": "Your clipboard contains: 'The quick brown fox jumps over the lazy dog. This is a sample sentence for testing purposes.' — that's 17 words."},
    ]))

    examples.append(_make_multi_step("Get my clipboard contents, make them all uppercase, and put them back", [
        {"thought": "Step 1: Get the current clipboard contents.",
         "action": "clipboard", "action_input": {"action": "get"},
         "observation": "Clipboard contents:\nhello world from titan"},
        {"thought": "Step 2: Convert to uppercase and set it back on the clipboard.",
         "action": "clipboard", "action_input": {"action": "set", "text": "HELLO WORLD FROM TITAN"},
         "observation": "Clipboard set to: HELLO WORLD FROM TITAN"},
        {"final_thought": "I retrieved the clipboard text, converted it to uppercase, and put it back.",
         "answer": "I converted your clipboard text to uppercase. It now contains: 'HELLO WORLD FROM TITAN' (was 'hello world from titan')."},
    ]))

    # -- NEW BATCH 2: Additional clipboard examples --
    examples.append(_make_multi_step("Copy text from the browser and paste it into a Word document", [
        {"thought": "Step 1: Focus the browser and select the text. Let me use Ctrl+A to select all visible text first, then copy it.",
         "action": "window_control", "action_input": {"action": "focus", "title": "Chrome"},
         "observation": "Focused window: \"Article - Google Chrome\""},
        {"thought": "Step 2: Select all text on the page and copy it.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+a"},
         "observation": "Pressed: ctrl+a"},
        {"thought": "Step 3: Copy the selected text.",
         "action": "clipboard", "action_input": {"action": "copy"},
         "observation": "Clipboard contents:\nThe Benefits of Remote Work\n\nRemote work has become increasingly popular...\n(truncated to 500 chars)"},
        {"thought": "Step 4: Switch to Word and paste.",
         "action": "window_control", "action_input": {"action": "focus", "title": "Word"},
         "observation": "Focused window: \"Document1 - Microsoft Word\""},
        {"thought": "Step 5: Paste the content.",
         "action": "clipboard", "action_input": {"action": "paste"},
         "observation": "Pasted clipboard contents (Ctrl+V)"},
        {"final_thought": "I copied text from the browser article and pasted it into Word.",
         "answer": "I copied the article 'The Benefits of Remote Work' from Chrome and pasted it into your Word document."},
    ]))

    examples.append(_make_multi_step("Get my clipboard, check if it's a URL, and if so open it in the browser", [
        {"thought": "Step 1: Get the clipboard contents to check if it's a URL.",
         "action": "clipboard", "action_input": {"action": "get"},
         "observation": "Clipboard contents:\nhttps://stackoverflow.com/questions/12345"},
        {"thought": "Step 2: The clipboard contains a URL (starts with https://). I'll open it in Chrome.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "chrome https://stackoverflow.com/questions/12345"},
         "observation": "Started chrome and navigated to https://stackoverflow.com/questions/12345"},
        {"final_thought": "The clipboard contained a URL, so I opened it in Chrome.",
         "answer": "Your clipboard contained a URL (https://stackoverflow.com/questions/12345), so I opened it in Chrome."},
    ]))

    examples.append(_make_example(
        "Set my clipboard to a JSON object with name and email",
        "The user wants a JSON object on the clipboard. I'll format it properly.",
        "clipboard", {"action": "set", "text": "{\"name\": \"John Doe\", \"email\": \"john@example.com\"}"},
        "Clipboard set to: {\"name\": \"John Doe\", \"email\": \"john@example.com\"}",
        "I set your clipboard to a JSON object: `{\"name\": \"John Doe\", \"email\": \"john@example.com\"}`. You can paste it with Ctrl+V.",
    ))

    examples.append(_make_multi_step("Copy the file path from the address bar in File Explorer", [
        {"thought": "Step 1: Focus File Explorer and click on the address bar to select the path.",
         "action": "window_control", "action_input": {"action": "focus", "title": "Explorer"},
         "observation": "Focused window: \"Documents\""},
        {"thought": "Step 2: Click on the address bar. In File Explorer, clicking the address bar or pressing Ctrl+L selects the full path.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+l"},
         "observation": "Pressed: ctrl+l"},
        {"thought": "Step 3: The path should be selected. Now copy it.",
         "action": "clipboard", "action_input": {"action": "copy"},
         "observation": "Clipboard contents:\nC:\\Users\\treyd\\Documents"},
        {"final_thought": "I copied the current folder path from File Explorer.",
         "answer": "I copied the folder path from File Explorer. Your clipboard now contains: C:\\Users\\treyd\\Documents"},
    ]))

    return examples


# =====================================================================
# Category 8: App Discovery & Launch (~20)
# =====================================================================

def _app_discovery_examples() -> List[dict]:
    examples = []

    # -- Launch by friendly names --
    launch_examples = [
        ("Open VS Code",
         "The user wants VS Code. 'vscode' and 'code' are common aliases. system_control with start_program handles name resolution.",
         "code", "Started: C:\\Users\\treyd\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe",
         "VS Code is now open."),

        ("Launch Discord",
         "The user wants Discord. I'll use system_control to launch it by name.",
         "discord", "Started: C:\\Users\\treyd\\AppData\\Local\\Discord\\Update.exe",
         "Discord is now opening."),

        ("Open File Explorer",
         "The user wants File Explorer. The command is 'explorer'.",
         "explorer", "Started: explorer",
         "File Explorer is now open."),

        ("Start OBS",
         "The user wants OBS Studio for recording/streaming. I'll launch it by name.",
         "obs", "Started: C:\\Program Files\\obs-studio\\bin\\64bit\\obs64.exe",
         "OBS Studio is now open."),

        ("Open Notepad++",
         "The user wants Notepad++, not regular Notepad. I'll use the specific name.",
         "notepad++", "Started: C:\\Program Files\\Notepad++\\notepad++.exe",
         "Notepad++ is now open."),

        ("Launch Blender",
         "The user wants Blender for 3D modeling.",
         "blender", "Started: C:\\Program Files\\Blender Foundation\\Blender\\blender.exe",
         "Blender is now opening."),

        ("Open Microsoft Word",
         "The user wants Word. The executable is typically 'winword'.",
         "winword", "Started: winword",
         "Microsoft Word is now open."),

        ("Open Paint",
         "The user wants Microsoft Paint. The executable is 'mspaint'.",
         "mspaint", "Started: mspaint",
         "Paint is now open."),
    ]

    for user_msg, thought, target, obs, answer in launch_examples:
        examples.append(_make_example(
            user_msg, thought,
            "system_control", {"action": "start_program", "target": target},
            obs, answer,
        ))

    # -- App not installed --
    examples.append(_make_example(
        "Open Photoshop",
        "The user wants Photoshop. I'll try to launch it. If it's not installed, system_control will report an error.",
        "system_control", {"action": "start_program", "target": "photoshop"},
        "Error: Failed to start 'photoshop': The system cannot find the file specified.",
        "Photoshop doesn't appear to be installed on this system. Would you like me to help you find and install it?",
        final_thought="Photoshop was not found. It's likely not installed.",
    ))

    examples.append(_make_example(
        "Open IntelliJ",
        "The user wants IntelliJ IDEA. I'll try to launch it.",
        "system_control", {"action": "start_program", "target": "idea64"},
        "Error: Failed to start 'idea64': The system cannot find the file specified.",
        "IntelliJ IDEA doesn't appear to be installed. Would you like me to search for it or help install it?",
        final_thought="IntelliJ was not found at common paths.",
    ))

    # -- Fuzzy name matching --
    examples.append(_make_example(
        "Open spotfy",
        "The user probably means 'Spotify' (with a typo). The app discovery system should handle fuzzy matching. I'll try 'spotify'.",
        "system_control", {"action": "start_program", "target": "spotify"},
        "Started: C:\\Users\\treyd\\AppData\\Roaming\\Spotify\\Spotify.exe",
        "I opened Spotify (I figured you meant Spotify despite the typo).",
    ))

    examples.append(_make_example(
        "Open vscode",
        "The user said 'vscode' which is a common alias for Visual Studio Code. The app discovery resolves this to 'code'.",
        "system_control", {"action": "start_program", "target": "vscode"},
        "Started: C:\\Users\\treyd\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe",
        "VS Code is now open.",
    ))

    # -- "What apps do I have?" --
    examples.append(_make_direct(
        "What apps do I have installed?",
        "The user wants to know their installed applications. If app discovery is available in my context, I can reference the installed apps list from my system prompt. Otherwise, I can check via shell.",
        "Based on the apps I've detected on your system, you have:\n- Browsers: Chrome, Firefox, Edge, Brave\n- Development: VS Code, Notepad++\n- Media: Spotify, VLC, OBS\n- Gaming: Steam, Discord\n- Creative: Blender, GIMP, Audacity\n- Utilities: 7-Zip, WinRAR\nAnd many more. Would you like me to search for a specific application?",
    ))

    examples.append(_make_example(
        "Is Slack installed on my computer?",
        "The user wants to check if Slack is installed. I'll try to launch it — if it fails, it's not installed.",
        "shell", {"command": "Get-ChildItem 'C:\\Program Files', 'C:\\Program Files (x86)', $env:LOCALAPPDATA -Recurse -Name slack.exe -ErrorAction SilentlyContinue | Select-Object -First 1"},
        "C:\\Users\\treyd\\AppData\\Local\\slack\\slack.exe",
        "Yes, Slack is installed at C:\\Users\\treyd\\AppData\\Local\\slack\\slack.exe. Would you like me to open it?",
    ))

    # -- NEW: More fuzzy name matching scenarios --
    examples.append(_make_example(
        "Open firefoks",
        "The user likely means 'Firefox' (with a typo). I'll correct the name and try launching Firefox.",
        "system_control", {"action": "start_program", "target": "firefox"},
        "Started: C:\\Program Files\\Mozilla Firefox\\firefox.exe",
        "I opened Firefox (I assumed you meant Firefox despite the typo).",
    ))

    examples.append(_make_example(
        "Launch the text editor",
        "The user wants a text editor but didn't specify which one. 'Notepad' is the default Windows text editor and the safest default. If they have Notepad++ or VS Code, they likely would have named it specifically.",
        "system_control", {"action": "start_program", "target": "notepad"},
        "Started: notepad",
        "I opened Notepad, the default Windows text editor. If you'd prefer a different editor like Notepad++ or VS Code, just let me know.",
    ))

    examples.append(_make_example(
        "Open cmd",
        "The user wants the Command Prompt. 'cmd' is the standard shorthand for the Windows Command Prompt.",
        "system_control", {"action": "start_program", "target": "cmd"},
        "Started: cmd",
        "I opened the Command Prompt (cmd).",
    ))

    # -- NEW: Launch by category --
    examples.append(_make_example(
        "Open my browser",
        "The user wants 'my browser' without specifying which one. I should launch the system's default browser. On Windows, I can use start_program with a URL or the default browser. Chrome is the most common browser, but I'll try the default browser approach.",
        "system_control", {"action": "start_program", "target": "chrome"},
        "Started: chrome",
        "I opened Chrome (your default browser). If you use a different browser, let me know and I'll open that instead.",
    ))

    examples.append(_make_example(
        "Open a media player",
        "The user wants a media player. Common options on Windows include VLC, Windows Media Player, and Groove Music. VLC is the most versatile and commonly installed third-party player.",
        "system_control", {"action": "start_program", "target": "vlc"},
        "Started: C:\\Program Files\\VideoLAN\\VLC\\vlc.exe",
        "I opened VLC media player. You can drag and drop media files into it to play them.",
    ))

    examples.append(_make_direct(
        "Open my email client",
        "The user wants their email client. Common options include Outlook, Thunderbird, and web-based email in the browser. Without knowing which one they use, I should ask or try Outlook first since it's the most common desktop email client on Windows.",
        "I'll try opening your email client. Do you use:\n1. Outlook (desktop)\n2. Gmail/Yahoo (web-based in browser)\n3. Thunderbird\n\nIf you tell me which one, I can open it right away. Or I can try Outlook first — would you like me to do that?",
    ))

    # -- NEW: Launch with arguments --
    examples.append(_make_example(
        "Open VS Code with my project folder at C:\\Users\\treyd\\Projects\\myapp",
        "The user wants to open VS Code with a specific folder. I can pass the folder path as an argument to the 'code' command.",
        "system_control", {"action": "start_program", "target": "code C:\\Users\\treyd\\Projects\\myapp"},
        "Started: code C:\\Users\\treyd\\Projects\\myapp",
        "I opened VS Code with your 'myapp' project folder.",
    ))

    examples.append(_make_example(
        "Open Chrome in incognito mode",
        "The user wants Chrome in incognito mode. I need to pass the --incognito flag.",
        "system_control", {"action": "start_program", "target": "chrome --incognito"},
        "Started: chrome --incognito",
        "I opened Chrome in incognito (private browsing) mode.",
    ))

    examples.append(_make_example(
        "Open Notepad with the file C:\\Users\\treyd\\Documents\\notes.txt",
        "The user wants to open a specific file in Notepad. I'll pass the file path as an argument.",
        "system_control", {"action": "start_program", "target": "notepad C:\\Users\\treyd\\Documents\\notes.txt"},
        "Started: notepad C:\\Users\\treyd\\Documents\\notes.txt",
        "I opened notes.txt in Notepad.",
    ))

    # -- NEW: "What can I use for..." questions --
    examples.append(_make_direct(
        "What can I use for editing videos?",
        "The user is asking about video editing software. I should suggest both installed and popular options. Common choices include DaVinci Resolve (free), Premiere Pro, Shotcut, and others. I should check what they have installed first, but I can provide general recommendations.",
        "For video editing, here are some popular options:\n\n**Free:**\n- DaVinci Resolve — Professional-grade, free version is very capable\n- Shotcut — Open source, easy to learn\n- OpenShot — Simple and beginner-friendly\n\n**Paid:**\n- Adobe Premiere Pro — Industry standard\n- Sony Vegas Pro — Popular among YouTubers\n\n**Already on Windows:**\n- Clipchamp — Built into Windows 11\n\nWould you like me to check if any of these are installed, or help you download one?",
    ))

    examples.append(_make_direct(
        "What program should I use to edit PDFs?",
        "The user wants PDF editing software. I should provide options ranging from free to paid, and note what might already be available on their system.",
        "For editing PDFs, you have several options:\n\n**Free:**\n- Microsoft Edge — Can annotate and fill PDF forms (already installed)\n- LibreOffice Draw — Can edit PDF text and images\n- PDF-XChange Editor — Free version with many features\n\n**Paid:**\n- Adobe Acrobat Pro — Full PDF editing capabilities\n- Foxit PDF Editor — Lighter alternative to Adobe\n\n**Online (no install):**\n- SmallPDF.com — Quick edits in browser\n- iLovePDF.com — Merge, split, convert PDFs\n\nWould you like me to open a PDF in Edge for quick editing, or install a dedicated PDF editor?",
    ))

    examples.append(_make_multi_step("What can I use to write code on this computer?", [
        {"thought": "The user wants to know about code editors on their system. Let me check what development tools are installed.",
         "action": "shell", "action_input": {"command": "Get-ChildItem 'C:\\Program Files', 'C:\\Program Files (x86)', $env:LOCALAPPDATA -Recurse -Include code.exe,notepad++.exe,idea64.exe,sublime_text.exe,devenv.exe -ErrorAction SilentlyContinue | Select-Object -First 10 Name, DirectoryName"},
         "observation": "Name            DirectoryName\n----            -------------\nCode.exe        C:\\Users\\treyd\\AppData\\Local\\Programs\\Microsoft VS Code\nnotepad++.exe   C:\\Program Files\\Notepad++"},
        {"final_thought": "I found VS Code and Notepad++ installed on the system.",
         "answer": "You have these code editors installed:\n1. **VS Code** — Full-featured IDE with extensions, debugging, Git integration\n2. **Notepad++** — Lightweight editor with syntax highlighting\n\nYou also have **Notepad** (built into Windows) for basic text editing.\n\nWould you like me to open one of these?"},
    ]))

    # -- NEW BATCH 2: Additional app discovery examples --
    examples.append(_make_example(
        "Open the Windows Terminal",
        "The user wants Windows Terminal specifically (not PowerShell or cmd). The executable is 'wt' on modern Windows 11.",
        "system_control", {"action": "start_program", "target": "wt"},
        "Started: C:\\Users\\treyd\\AppData\\Local\\Microsoft\\WindowsApps\\wt.exe",
        "I opened Windows Terminal.",
    ))

    examples.append(_make_example(
        "Open gimp",
        "The user wants GIMP, the open-source image editor. I'll try launching it by name.",
        "system_control", {"action": "start_program", "target": "gimp"},
        "Started: C:\\Program Files\\GIMP 2\\bin\\gimp-2.10.exe",
        "GIMP is now opening. It may take a moment to load its plugins and resources.",
    ))

    examples.append(_make_multi_step("Open my default PDF viewer with the file report.pdf on my Desktop", [
        {"thought": "The user wants to open a PDF with their default PDF viewer. I can launch the file directly and Windows will use the default associated application.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "C:\\Users\\treyd\\Desktop\\report.pdf"},
         "observation": "Started: C:\\Users\\treyd\\Desktop\\report.pdf"},
        {"final_thought": "The PDF was opened with the default viewer.",
         "answer": "I opened report.pdf from your Desktop. It should be opening in your default PDF viewer (likely Edge, Adobe Reader, or Foxit)."},
    ]))

    examples.append(_make_direct(
        "What screenshot tools are available on my computer?",
        "The user wants to know about screenshot tools. Windows has several built-in options, and there may be third-party tools installed too.",
        "Windows has several built-in screenshot tools:\n1. **Snipping Tool** (Win+Shift+S) — Capture regions, windows, or full screen\n2. **Print Screen** key — Captures full screen to clipboard\n3. **Win+Print Screen** — Saves screenshot to Pictures\\Screenshots\n4. **Game Bar** (Win+G) — Screenshots and screen recording\n\nWould you like me to check if you have any third-party screenshot tools installed (like Greenshot, ShareX, or Lightshot)?",
    ))

    examples.append(_make_example(
        "Launch PowerShell as administrator",
        "The user wants an elevated PowerShell. I need to use start_program with elevation. The standard approach is to use 'Start-Process PowerShell -Verb RunAs' via shell.",
        "shell", {"command": "Start-Process PowerShell -Verb RunAs"},
        "Started elevated PowerShell process.",
        "I launched PowerShell as Administrator. A UAC prompt may have appeared asking for confirmation.",
    ))

    return examples


# =====================================================================
# Phase 1: App-Aware Training Data
# =====================================================================

_SYSTEM_PROMPT_WITH_APPS_TEMPLATE = """\
You are Sovereign Titan, an autonomous AI operating system with full system access.

{tools_description}

{app_summary}

FORMAT: Always reply with THOUGHT then either ACTION+ACTION_INPUT or ANSWER.

THOUGHT: [your reasoning]
ACTION: [tool_name]
ACTION_INPUT: {{"param": "value"}}

OR

THOUGHT: [your reasoning]
ANSWER: [plain language response]

RULES:
- ACTION_INPUT must be flat JSON with double quotes.
- Do NOT write OBSERVATION — the system provides it.
- One ACTION per turn. Think step-by-step.
- When asked to open/launch a program, CHECK THE INSTALLED APPS LIST FIRST.
  If the app is in the list, use system_control directly — do NOT web_search for it.
- For visual tasks: LOOK → IDENTIFY → ACT → VERIFY."""

_SAMPLE_APP_SUMMARY = (
    "Installed apps (1693 total, showing top matches): Chrome, Discord, "
    "RSI Launcher, OBS Studio, VS Code, Spotify, Steam, Firefox, Blender, "
    "GIMP, Audacity, VLC, 7-Zip, Notepad++, Windows Terminal, "
    "PowerShell, File Explorer, Microsoft Edge, Paint, Snipping Tool"
)


def _app_aware_system_prompt() -> str:
    return _SYSTEM_PROMPT_WITH_APPS_TEMPLATE.format(
        tools_description=_TOOLS_DESCRIPTION,
        app_summary=_SAMPLE_APP_SUMMARY,
    )


def _make_app_aware_example(
    user_msg: str,
    thought: str,
    action: str,
    action_input: dict,
    observation: str,
    answer: str,
    final_thought: str = "I have the result.",
) -> dict:
    """Single tool-call example using the app-aware system prompt."""
    return {
        "messages": [
            {"role": "system", "content": _app_aware_system_prompt()},
            {"role": "user", "content": user_msg},
            {"role": "assistant", "content": (
                f"THOUGHT: {thought}\n"
                f"ACTION: {action}\n"
                f"ACTION_INPUT: {json.dumps(action_input)}"
            )},
            {"role": "user", "content": f"OBSERVATION: {observation}"},
            {"role": "assistant", "content": (
                f"THOUGHT: {final_thought}\n"
                f"ANSWER: {answer}"
            )},
        ]
    }


def _make_app_aware_multi_step(user_msg: str, steps: List[dict]) -> dict:
    """Multi-step example using the app-aware system prompt."""
    messages = [
        {"role": "system", "content": _app_aware_system_prompt()},
        {"role": "user", "content": user_msg},
    ]
    for step in steps:
        if "action" in step:
            messages.append({"role": "assistant", "content": (
                f"THOUGHT: {step['thought']}\n"
                f"ACTION: {step['action']}\n"
                f"ACTION_INPUT: {json.dumps(step['action_input'])}"
            )})
            messages.append({"role": "user", "content": (
                f"OBSERVATION: {step.get('observation', 'Success.')}"
            )})
        if "answer" in step:
            ft = step.get("final_thought", "Task complete.")
            messages.append({"role": "assistant", "content": (
                f"THOUGHT: {ft}\n"
                f"ANSWER: {step['answer']}"
            )})
    return {"messages": messages}


def _app_aware_launch_examples() -> List[dict]:
    """~50 app-aware launch examples teaching the model to reference the installed apps list."""
    examples = []

    # ---- Direct launch (installed) — 20 examples ----
    direct_launches = [
        ("Open RSI Launcher",
         "The user wants RSI Launcher. I can see 'RSI Launcher' in my installed apps list, so I'll launch it directly with system_control — no need to search the web.",
         "RSI Launcher",
         "Started: C:\\Program Files\\Roberts Space Industries\\RSI Launcher\\RSI Launcher.exe",
         "RSI Launcher is now opening."),
        ("Launch Discord",
         "The user wants Discord. Checking my installed apps list — Discord is listed. I'll use system_control to launch it directly.",
         "discord",
         "Started: C:\\Users\\treyd\\AppData\\Local\\Discord\\Update.exe",
         "Discord is now opening."),
        ("Open Chrome",
         "The user wants Chrome. I see 'Chrome' in my installed apps list. I'll launch it with system_control.",
         "chrome",
         "Started: chrome",
         "Chrome is now open."),
        ("Open OBS Studio",
         "The user wants OBS Studio. Checking installed apps — 'OBS Studio' is in the list. I'll launch it directly with system_control.",
         "obs",
         "Started: C:\\Program Files\\obs-studio\\bin\\64bit\\obs64.exe",
         "OBS Studio is now open."),
        ("Launch VS Code",
         "The user wants VS Code. I can see 'VS Code' in my installed apps list, so I'll use system_control directly.",
         "code",
         "Started: C:\\Users\\treyd\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe",
         "VS Code is now open."),
        ("Open Spotify",
         "The user wants Spotify. It's in my installed apps list. I'll launch it directly — no need to search.",
         "spotify",
         "Started: C:\\Users\\treyd\\AppData\\Roaming\\Spotify\\Spotify.exe",
         "Spotify is now opening."),
        ("Start Steam",
         "The user wants Steam. I see 'Steam' in my installed apps list. Launching directly with system_control.",
         "steam",
         "Started: C:\\Program Files (x86)\\Steam\\steam.exe",
         "Steam is now opening."),
        ("Open Firefox",
         "The user wants Firefox. Checking my installed apps — Firefox is there. I'll launch it directly.",
         "firefox",
         "Started: C:\\Program Files\\Mozilla Firefox\\firefox.exe",
         "Firefox is now open."),
        ("Launch Blender",
         "The user wants Blender. I see 'Blender' in my installed apps list, so system_control is the right tool.",
         "blender",
         "Started: C:\\Program Files\\Blender Foundation\\Blender\\blender.exe",
         "Blender is now opening."),
        ("Open GIMP",
         "The user wants GIMP. Checking my installed apps list — GIMP is listed. I'll launch it directly.",
         "gimp",
         "Started: C:\\Program Files\\GIMP 2\\bin\\gimp-2.10.exe",
         "GIMP is now opening."),
        ("Open Audacity",
         "The user wants Audacity. I can see 'Audacity' in my installed apps list. Launching with system_control.",
         "audacity",
         "Started: C:\\Program Files\\Audacity\\audacity.exe",
         "Audacity is now open."),
        ("Launch VLC",
         "The user wants VLC media player. It's in my installed apps list. I'll use system_control directly.",
         "vlc",
         "Started: C:\\Program Files\\VideoLAN\\VLC\\vlc.exe",
         "VLC media player is now open."),
        ("Open Notepad++",
         "The user wants Notepad++. Checking installed apps — 'Notepad++' is in the list. Direct launch with system_control.",
         "notepad++",
         "Started: C:\\Program Files\\Notepad++\\notepad++.exe",
         "Notepad++ is now open."),
        ("Open Windows Terminal",
         "The user wants Windows Terminal. I see 'Windows Terminal' in my installed apps list. I'll launch it.",
         "wt",
         "Started: C:\\Users\\treyd\\AppData\\Local\\Microsoft\\WindowsApps\\wt.exe",
         "Windows Terminal is now open."),
        ("Launch Microsoft Edge",
         "The user wants Edge. 'Microsoft Edge' is in my installed apps list. I'll use system_control.",
         "msedge",
         "Started: msedge",
         "Microsoft Edge is now open."),
        ("Open 7-Zip",
         "The user wants 7-Zip. It's in my installed apps list. I'll launch it directly.",
         "7zFM",
         "Started: C:\\Program Files\\7-Zip\\7zFM.exe",
         "7-Zip File Manager is now open."),
        ("Open Paint",
         "The user wants Paint. I see 'Paint' in my installed apps list. I'll launch it with system_control.",
         "mspaint",
         "Started: mspaint",
         "Paint is now open."),
        ("Launch Snipping Tool",
         "The user wants Snipping Tool. Checking installed apps — 'Snipping Tool' is there. Direct launch.",
         "snippingtool",
         "Started: snippingtool",
         "Snipping Tool is now open."),
        ("Open File Explorer",
         "The user wants File Explorer. It's in my installed apps list. I'll launch it with system_control.",
         "explorer",
         "Started: explorer",
         "File Explorer is now open."),
        ("Start PowerShell",
         "The user wants PowerShell. I see 'PowerShell' in my installed apps list. Launching directly.",
         "powershell",
         "Started: powershell",
         "PowerShell is now open."),
    ]

    for user_msg, thought, target, obs, answer in direct_launches:
        examples.append(_make_app_aware_example(
            user_msg, thought,
            "system_control", {"action": "start_program", "target": target},
            obs, answer,
        ))

    # ---- Alias resolution — 10 examples ----
    alias_examples = [
        ("Open code",
         "'code' is an alias for VS Code, which I can see in my installed apps list. I'll launch it with system_control.",
         "code",
         "Started: C:\\Users\\treyd\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe",
         "VS Code is now open (launched via the 'code' alias)."),
        ("Launch vscode",
         "'vscode' is a common alias for Visual Studio Code. I see 'VS Code' in my installed apps list. Direct launch.",
         "vscode",
         "Started: C:\\Users\\treyd\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe",
         "VS Code is now open."),
        ("Open obs",
         "'obs' refers to OBS Studio, which is in my installed apps list. I'll launch it directly.",
         "obs",
         "Started: C:\\Program Files\\obs-studio\\bin\\64bit\\obs64.exe",
         "OBS Studio is now open."),
        ("Start wt",
         "'wt' is the command-line alias for Windows Terminal. I see 'Windows Terminal' in my installed apps list.",
         "wt",
         "Started: C:\\Users\\treyd\\AppData\\Local\\Microsoft\\WindowsApps\\wt.exe",
         "Windows Terminal is now open."),
        ("Open rsi",
         "'rsi' likely refers to RSI Launcher. I see 'RSI Launcher' in my installed apps list. I'll launch it.",
         "RSI Launcher",
         "Started: C:\\Program Files\\Roberts Space Industries\\RSI Launcher\\RSI Launcher.exe",
         "RSI Launcher is now opening."),
        ("Launch star citizen",
         "The user wants Star Citizen. That's launched via 'RSI Launcher' which is in my installed apps list. I'll open the launcher.",
         "RSI Launcher",
         "Started: C:\\Program Files\\Roberts Space Industries\\RSI Launcher\\RSI Launcher.exe",
         "RSI Launcher is now opening. You can launch Star Citizen from within the launcher."),
        ("Open the music app",
         "The user wants a music app. I see 'Spotify' in my installed apps list — that's the most likely music app. I'll launch it.",
         "spotify",
         "Started: C:\\Users\\treyd\\AppData\\Roaming\\Spotify\\Spotify.exe",
         "I opened Spotify, your installed music app."),
        ("Launch my streaming software",
         "The user wants streaming software. I see 'OBS Studio' in my installed apps list — that's the standard streaming tool. I'll launch it.",
         "obs",
         "Started: C:\\Program Files\\obs-studio\\bin\\64bit\\obs64.exe",
         "I opened OBS Studio, your streaming software."),
        ("Open the image editor",
         "The user wants an image editor. I see 'GIMP' in my installed apps list. I'll launch GIMP.",
         "gimp",
         "Started: C:\\Program Files\\GIMP 2\\bin\\gimp-2.10.exe",
         "I opened GIMP, your installed image editor."),
        ("Open the game launcher",
         "The user wants a game launcher. I see both 'Steam' and 'RSI Launcher' in my installed apps list. Steam is the more general game launcher, so I'll open that.",
         "steam",
         "Started: C:\\Program Files (x86)\\Steam\\steam.exe",
         "I opened Steam. If you wanted RSI Launcher instead, just let me know."),
    ]

    for user_msg, thought, target, obs, answer in alias_examples:
        examples.append(_make_app_aware_example(
            user_msg, thought,
            "system_control", {"action": "start_program", "target": target},
            obs, answer,
        ))

    # ---- Not installed — 8 examples ----
    examples.append(_make_app_aware_example(
        "Open Photoshop",
        "The user wants Photoshop. I'm checking my installed apps list — Photoshop is NOT listed. I'll try to launch it anyway in case it was missed, but it will likely fail.",
        "system_control", {"action": "start_program", "target": "photoshop"},
        "Error: Failed to start 'photoshop': The system cannot find the file specified.",
        "Photoshop is not installed on your system. You have GIMP installed, which is a free alternative. Would you like me to open GIMP instead?",
        final_thought="Photoshop failed to launch — it's not installed. GIMP is a similar app in the installed list.",
    ))

    examples.append(_make_app_aware_example(
        "Launch Adobe Premiere",
        "The user wants Premiere Pro. Checking installed apps — it's not in the list. I'll try anyway.",
        "system_control", {"action": "start_program", "target": "premiere"},
        "Error: Failed to start 'premiere': The system cannot find the file specified.",
        "Adobe Premiere is not installed. For video editing, you could try DaVinci Resolve (free) or Clipchamp (built into Windows). Want me to help install one?",
        final_thought="Premiere is not installed. I should suggest alternatives.",
    ))

    examples.append(_make_app_aware_example(
        "Open Slack",
        "The user wants Slack. I'm checking my installed apps list — Slack is NOT listed. I'll try to launch it.",
        "system_control", {"action": "start_program", "target": "slack"},
        "Error: Failed to start 'slack': The system cannot find the file specified.",
        "Slack doesn't appear to be installed. You have Discord installed if you need a messaging app. Would you like me to open Discord, or help install Slack?",
        final_thought="Slack is not installed. Discord is a similar app that IS installed.",
    ))

    examples.append(_make_app_aware_example(
        "Open Zoom",
        "The user wants Zoom. Checking my installed apps list — Zoom is not there. I'll attempt the launch.",
        "system_control", {"action": "start_program", "target": "zoom"},
        "Error: Failed to start 'zoom': The system cannot find the file specified.",
        "Zoom is not installed on your system. Would you like me to search for the download link, or would you prefer to use a browser-based alternative?",
        final_thought="Zoom is not installed and there's no close alternative in the installed apps.",
    ))

    examples.append(_make_app_aware_example(
        "Open After Effects",
        "The user wants After Effects. It's not in my installed apps list. I'll try anyway.",
        "system_control", {"action": "start_program", "target": "afterfx"},
        "Error: Failed to start 'afterfx': The system cannot find the file specified.",
        "After Effects is not installed. For motion graphics, Blender (which you have installed) has some compositing capabilities. Want me to open Blender, or help find After Effects?",
        final_thought="After Effects is not installed. Blender is partially similar and IS installed.",
    ))

    examples.append(_make_app_aware_example(
        "Launch Notion",
        "The user wants Notion. Checking my installed apps list — Notion is not there.",
        "system_control", {"action": "start_program", "target": "notion"},
        "Error: Failed to start 'notion': The system cannot find the file specified.",
        "Notion is not installed on your computer. You can use Notion in the browser at notion.so — want me to open that?",
        final_thought="Notion is not installed, but it has a web version.",
    ))

    examples.append(_make_app_aware_example(
        "Open Logic Pro",
        "The user wants Logic Pro. That's a macOS-only application and won't be on a Windows system. Checking installed apps confirms it's not there.",
        "system_control", {"action": "start_program", "target": "logic pro"},
        "Error: Failed to start 'logic pro': The system cannot find the file specified.",
        "Logic Pro is a macOS-only application and isn't available on Windows. For audio production, you have Audacity installed. Other Windows options include FL Studio, Ableton, or Reaper. Want me to open Audacity?",
        final_thought="Logic Pro is macOS-only. Audacity is an installed alternative.",
    ))

    examples.append(_make_app_aware_example(
        "Open Figma",
        "The user wants Figma. It's not in my installed apps list. However, Figma works in the browser.",
        "system_control", {"action": "start_program", "target": "figma"},
        "Error: Failed to start 'figma': The system cannot find the file specified.",
        "Figma desktop app isn't installed, but Figma works great in the browser. Want me to open figma.com in Chrome?",
        final_thought="Figma is not installed but has a web version. Chrome IS installed.",
    ))

    # ---- Website vs app — 5 examples ----
    examples.append(_make_app_aware_example(
        "Open YouTube",
        "The user wants to open YouTube. YouTube is a website, not a desktop app — it won't be in my installed apps list. I should open it in Chrome (which IS installed) with the URL.",
        "system_control", {"action": "start_program", "target": "chrome https://youtube.com"},
        "Started: chrome https://youtube.com",
        "YouTube is now open in Chrome.",
    ))

    examples.append(_make_app_aware_example(
        "Open Gmail",
        "The user wants Gmail. Gmail is a web service, not a desktop app. I should open it in Chrome (installed) with the URL.",
        "system_control", {"action": "start_program", "target": "chrome https://mail.google.com"},
        "Started: chrome https://mail.google.com",
        "Gmail is now open in Chrome.",
    ))

    examples.append(_make_app_aware_example(
        "Open Twitter",
        "The user wants Twitter/X. That's a website, not an installed app. I'll open it in Chrome.",
        "system_control", {"action": "start_program", "target": "chrome https://x.com"},
        "Started: chrome https://x.com",
        "Twitter/X is now open in Chrome.",
    ))

    examples.append(_make_app_aware_example(
        "Open Reddit",
        "The user wants Reddit. It's a website. I'll open it in Chrome which is installed.",
        "system_control", {"action": "start_program", "target": "chrome https://reddit.com"},
        "Started: chrome https://reddit.com",
        "Reddit is now open in Chrome.",
    ))

    examples.append(_make_app_aware_multi_step("Play lo-fi music on YouTube", [
        {"thought": "The user wants to play lo-fi music on YouTube. This is a multi-step task: first I need to search for a lo-fi music stream URL, then open it in the browser. YouTube is a website, not an installed app. Let me search first.",
         "action": "web_search", "action_input": {"query": "lo-fi hip hop radio YouTube live stream"},
         "observation": "Results:\n1. \"lofi hip hop radio - beats to relax/study to\" - https://www.youtube.com/watch?v=jfKfPfyJRdk\n2. \"Lofi Girl - YouTube\" - https://www.youtube.com/channel/UCSJ4gkVC6NrvII8umztf0Ow"},
        {"thought": "I found the lo-fi stream URL. Now I'll open it in Chrome (which is in my installed apps list) with the specific video URL.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "chrome https://www.youtube.com/watch?v=jfKfPfyJRdk"},
         "observation": "Started: chrome https://www.youtube.com/watch?v=jfKfPfyJRdk"},
        {"final_thought": "The lo-fi stream is now playing in Chrome.",
         "answer": "I found and opened the 'lofi hip hop radio - beats to relax/study to' stream on YouTube. It should be playing now."},
    ]))

    # ---- Contrast pairs — 7 examples ----
    # "Open Discord" (installed) vs "Download Discord" (web_search)
    examples.append(_make_app_aware_example(
        "Open Discord",
        "The user wants to open Discord. I see 'Discord' in my installed apps list. I'll launch it directly with system_control — no need to search the web.",
        "system_control", {"action": "start_program", "target": "discord"},
        "Started: C:\\Users\\treyd\\AppData\\Local\\Discord\\Update.exe",
        "Discord is now opening.",
    ))

    examples.append(_make_app_aware_example(
        "Download Discord",
        "The user wants to DOWNLOAD Discord, not open it. Even though Discord is installed, the user specifically wants the download. I should search for the Discord download page.",
        "web_search", {"query": "Discord download official"},
        "Results:\n1. \"Download Discord - Your Place to Talk and Hang Out\" - https://discord.com/download",
        "Here's the Discord download page: https://discord.com/download. You can download the latest version from there.",
        final_thought="I found the download page. Note: Discord is already installed on this system.",
    ))

    # "Open Chrome" vs "Search for Chrome alternatives"
    examples.append(_make_app_aware_example(
        "Open Chrome",
        "The user wants Chrome. It's in my installed apps list. Direct launch with system_control.",
        "system_control", {"action": "start_program", "target": "chrome"},
        "Started: chrome",
        "Chrome is now open.",
    ))

    examples.append(_make_app_aware_example(
        "Search for Chrome alternatives",
        "The user wants to SEARCH for alternatives to Chrome, not open Chrome. This requires web_search, not system_control.",
        "web_search", {"query": "best Chrome browser alternatives 2025"},
        "Results:\n1. \"Best Chrome Alternatives\" - Firefox, Brave, Vivaldi, Opera...\n2. \"Top 10 Browsers\" - ...",
        "Here are some Chrome alternatives:\n1. Firefox — privacy-focused, open source\n2. Brave — built-in ad blocking\n3. Vivaldi — highly customizable\n4. Opera — built-in VPN\nYou already have Firefox installed. Want me to open it?",
    ))

    # "Open OBS" vs "How to use OBS"
    examples.append(_make_app_aware_example(
        "Open OBS",
        "The user wants to open OBS. I see 'OBS Studio' in my installed apps list. Direct launch.",
        "system_control", {"action": "start_program", "target": "obs"},
        "Started: C:\\Program Files\\obs-studio\\bin\\64bit\\obs64.exe",
        "OBS Studio is now open.",
    ))

    examples.append(_make_app_aware_example(
        "How do I use OBS to stream?",
        "The user is asking for information about how to use OBS, not to open it. This is a knowledge question. Even though OBS is installed, they need a tutorial, so web_search is appropriate.",
        "web_search", {"query": "how to set up OBS Studio for streaming beginner guide"},
        "Results:\n1. \"OBS Studio Quickstart Guide\" - https://obsproject.com/wiki/OBS-Studio-Quickstart\n2. \"How to Stream with OBS\" - ...",
        "Here's how to get started streaming with OBS:\n1. Open OBS (it's installed on your system)\n2. Add a source: click '+' under Sources → Display Capture or Game Capture\n3. Go to Settings → Stream → select your platform (Twitch/YouTube)\n4. Enter your stream key\n5. Click 'Start Streaming'\n\nFor a detailed guide, check: https://obsproject.com/wiki/OBS-Studio-Quickstart",
    ))

    # "Open Steam" vs "Find free games on Steam"
    examples.append(_make_app_aware_example(
        "Find free games on Steam",
        "The user wants to find free games on Steam. This requires searching the web — I shouldn't just open Steam for this. web_search is the right tool.",
        "web_search", {"query": "best free games on Steam 2025"},
        "Results:\n1. \"Best Free Steam Games 2025\" - Counter-Strike 2, Dota 2, Team Fortress 2, Path of Exile...\n2. \"Top Free-to-Play Games\" - ...",
        "Here are some popular free games on Steam:\n1. Counter-Strike 2 — competitive FPS\n2. Dota 2 — MOBA\n3. Team Fortress 2 — team-based FPS\n4. Path of Exile — action RPG\n5. Apex Legends — battle royale\n\nSteam is installed on your system. Want me to open it so you can browse these?",
    ))

    return examples


# =====================================================================
# Phase 2: Plan-Tracking Training Data
# =====================================================================

def _plan_tracking_examples() -> List[dict]:
    """~30 examples teaching the model to track plan progress with step references."""
    examples = []

    # ---- 3-step workflows with step tracking ----
    examples.append(_make_multi_step("Search YouTube for lo-fi music and open it", [
        {"thought": "This is a 2-step task: 1) search for lo-fi music on YouTube, 2) open the result. Starting with step 1 — web_search.",
         "action": "web_search", "action_input": {"query": "lo-fi hip hop music YouTube"},
         "observation": "Results:\n1. \"lofi hip hop radio\" - https://www.youtube.com/watch?v=jfKfPfyJRdk"},
        {"thought": "Step 1 done — found the URL: https://www.youtube.com/watch?v=jfKfPfyJRdk. Now step 2: open this URL in Chrome.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "chrome https://www.youtube.com/watch?v=jfKfPfyJRdk"},
         "observation": "Started: chrome https://www.youtube.com/watch?v=jfKfPfyJRdk"},
        {"final_thought": "Both steps complete. Step 1: found URL. Step 2: opened in Chrome. Task done.",
         "answer": "I found the lofi hip hop radio stream and opened it in Chrome. It should be playing now."},
    ]))

    examples.append(_make_multi_step("Find the weather in Seattle and tell me", [
        {"thought": "This is a simple 2-step task: 1) search for Seattle weather, 2) report results. Starting step 1.",
         "action": "web_search", "action_input": {"query": "weather Seattle today"},
         "observation": "Results:\n1. \"Seattle Weather - 52°F, Partly Cloudy, 60% chance of rain\""},
        {"final_thought": "Step 1 done — I have the weather data. Step 2: report to user. No more tools needed.",
         "answer": "The weather in Seattle is currently 52°F and partly cloudy, with a 60% chance of rain."},
    ]))

    examples.append(_make_multi_step("Take a screenshot and save it to my Desktop", [
        {"thought": "This is a 2-step task: 1) take a screenshot, 2) save to Desktop. Starting step 1.",
         "action": "screen_capture", "action_input": {},
         "observation": "Screenshot captured: C:\\Users\\treyd\\AppData\\Local\\Temp\\screenshot_20250115_143022.png"},
        {"thought": "Step 1 done — screenshot captured at temp location. Now step 2: copy it to the Desktop.",
         "action": "shell", "action_input": {"command": "Copy-Item 'C:\\Users\\treyd\\AppData\\Local\\Temp\\screenshot_20250115_143022.png' 'C:\\Users\\treyd\\Desktop\\screenshot.png'"},
         "observation": "Success."},
        {"final_thought": "Both steps complete. Screenshot taken and saved to Desktop.",
         "answer": "I took a screenshot and saved it to your Desktop as 'screenshot.png'."},
    ]))

    # ---- 5-step workflows referencing plan by number ----
    examples.append(_make_multi_step("Search for a pasta recipe, save it to a file, and open it in Notepad", [
        {"thought": "This is a 3-step task: 1) web_search for a pasta recipe, 2) save the recipe to a file, 3) open in Notepad. Starting step 1.",
         "action": "web_search", "action_input": {"query": "simple pasta recipe"},
         "observation": "Results:\n1. \"Classic Spaghetti Aglio e Olio\" - Boil pasta. Sauté garlic in olive oil. Toss with pasta, red pepper flakes, parsley. 15 mins total."},
        {"thought": "Step 1 done — found a pasta recipe. Now step 2: save it to a file.",
         "action": "file_write", "action_input": {"path": "C:\\Users\\treyd\\Desktop\\recipe.txt", "content": "Classic Spaghetti Aglio e Olio\n\nIngredients:\n- Spaghetti\n- 4 cloves garlic, sliced\n- 1/4 cup olive oil\n- Red pepper flakes\n- Fresh parsley\n\nDirections:\n1. Boil pasta until al dente\n2. Sauté sliced garlic in olive oil until golden\n3. Toss drained pasta with garlic oil\n4. Add red pepper flakes and parsley\n\nTotal time: 15 minutes"},
         "observation": "File written: C:\\Users\\treyd\\Desktop\\recipe.txt (312 bytes)"},
        {"thought": "Step 2 done — recipe saved to Desktop. Now step 3: open it in Notepad.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "notepad C:\\Users\\treyd\\Desktop\\recipe.txt"},
         "observation": "Started: notepad C:\\Users\\treyd\\Desktop\\recipe.txt"},
        {"final_thought": "All 3 steps complete. 1) Found recipe. 2) Saved to file. 3) Opened in Notepad.",
         "answer": "Done! I found a pasta recipe (Spaghetti Aglio e Olio), saved it to your Desktop as 'recipe.txt', and opened it in Notepad."},
    ]))

    examples.append(_make_multi_step("Check what's on my screen, find the search bar, type 'hello', press Enter, then tell me what happened", [
        {"thought": "This is a 5-step task: 1) look at screen, 2) find search bar, 3) type 'hello', 4) press Enter, 5) report results. Starting step 1.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Chrome browser open on Google.com. Search bar centered at (~960, 400). Google logo above."},
        {"thought": "Step 1 done — I can see Chrome with Google. Step 2: the search bar is at (960, 400). I'll click it to focus it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 960, "y": 400},
         "observation": "Clicked at (960, 400)"},
        {"thought": "Step 2 done — clicked the search bar. Step 3: type 'hello'.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "hello"},
         "observation": "Typed: hello"},
        {"thought": "Step 3 done — typed 'hello'. Step 4: press Enter to search.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "enter"},
         "observation": "Pressed: enter"},
        {"thought": "Step 4 done — pressed Enter. Step 5: look at the screen to see what happened.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Chrome showing Google search results for 'hello'. Results include dictionary definition, translations, and the movie 'Hello' (2017)."},
        {"final_thought": "All 5 steps complete. I can report the results to the user.",
         "answer": "Here's what happened: I looked at your screen (Chrome was on Google), clicked the search bar, typed 'hello', and pressed Enter. Google now shows search results for 'hello' including the dictionary definition and translations."},
    ]))

    # ---- Failure at step 3 → adapt plan ----
    examples.append(_make_multi_step("Search for a cat video, open it in Chrome, and set volume to 80", [
        {"thought": "This is a 3-step task: 1) search for a cat video, 2) open in Chrome, 3) set volume. Starting step 1.",
         "action": "web_search", "action_input": {"query": "funny cat video YouTube"},
         "observation": "Results:\n1. \"Funny Cats Compilation\" - https://www.youtube.com/watch?v=abc123"},
        {"thought": "Step 1 done — found URL. Step 2: open it in Chrome.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "chrome https://www.youtube.com/watch?v=abc123"},
         "observation": "Started: chrome https://www.youtube.com/watch?v=abc123"},
        {"thought": "Step 2 done — video opened. Step 3: set volume to 80%.",
         "action": "audio_control", "action_input": {"action": "set_volume", "value": 80},
         "observation": "Error: Audio control service not available."},
        {"thought": "Step 3 failed — audio_control didn't work. I'll adapt and try using shell to set volume via PowerShell.",
         "action": "shell", "action_input": {"command": "Set-AudioDevice -PlaybackVolume 80"},
         "observation": "Error: Set-AudioDevice is not recognized."},
        {"final_thought": "Steps 1 and 2 succeeded but step 3 failed. I should be honest about this.",
         "answer": "I found and opened a funny cat video in Chrome. However, I wasn't able to set the volume to 80% — the audio control tools aren't responding. You can adjust the volume manually using the speaker icon in your taskbar."},
    ]))

    # ---- Examples with PROGRESS SO FAR blocks (simulating compressed context) ----
    examples.append(_make_multi_step("Search for Python tutorial, open the best result, and bookmark it", [
        {"thought": "This is a 3-step task. Starting step 1: search for Python tutorial.",
         "action": "web_search", "action_input": {"query": "best Python tutorial for beginners"},
         "observation": "Results:\n1. \"Python Tutorial - W3Schools\" - https://www.w3schools.com/python/"},
        {"thought": "PROGRESS SO FAR: Step 1 complete — found W3Schools Python tutorial. Moving to step 2: open the URL.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "chrome https://www.w3schools.com/python/"},
         "observation": "Started: chrome https://www.w3schools.com/python/"},
        {"thought": "PROGRESS SO FAR: Steps 1-2 complete. Found URL and opened it. Step 3: bookmark this page using Ctrl+D.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+d"},
         "observation": "Pressed: ctrl+d"},
        {"final_thought": "All 3 steps complete. Searched → opened → bookmarked.",
         "answer": "Done! I found the W3Schools Python tutorial, opened it in Chrome, and bookmarked it (Ctrl+D). You can find it in your bookmarks bar."},
    ]))

    # ---- More plan-tracking examples ----
    examples.append(_make_multi_step("Copy the text from Notepad and paste it into a new file on Desktop", [
        {"thought": "2-step task: 1) select all and copy from Notepad, 2) save to new file. I'll start by selecting all text in Notepad.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+a"},
         "observation": "Pressed: ctrl+a"},
        {"thought": "Step 1a done — text selected. Now copy it.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+c"},
         "observation": "Pressed: ctrl+c"},
        {"thought": "Step 1 done — text is in clipboard. Now step 2: read clipboard and write to new file.",
         "action": "clipboard", "action_input": {"action": "read"},
         "observation": "Clipboard content: This is my important note about the project deadline."},
        {"thought": "Got the clipboard text. Now write it to a file on Desktop.",
         "action": "file_write", "action_input": {"path": "C:\\Users\\treyd\\Desktop\\copied_text.txt", "content": "This is my important note about the project deadline."},
         "observation": "File written: C:\\Users\\treyd\\Desktop\\copied_text.txt"},
        {"final_thought": "All steps done: selected text, copied, read clipboard, saved to file.",
         "answer": "Done! I selected all text in Notepad, copied it, and saved it to 'copied_text.txt' on your Desktop."},
    ]))

    examples.append(_make_multi_step("List open windows, focus Discord, then type a message 'hello everyone'", [
        {"thought": "3-step task: 1) list windows, 2) focus Discord, 3) type message. Starting step 1.",
         "action": "window_control", "action_input": {"action": "list"},
         "observation": "Open windows (4):\n  [chrome] \"Google - Chrome\" (PID 1234)\n  [Discord] \"Discord\" (PID 5678)\n  [Code] \"main.py - VS Code\" (PID 9012)\n  [explorer] \"Documents\" (PID 3456)"},
        {"thought": "Step 1 done — I can see Discord is open (PID 5678). Step 2: focus the Discord window.",
         "action": "window_control", "action_input": {"action": "focus", "title": "Discord"},
         "observation": "Focused window: Discord"},
        {"thought": "Step 2 done — Discord is now focused. Step 3: type the message.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "hello everyone"},
         "observation": "Typed: hello everyone"},
        {"final_thought": "All 3 steps complete: listed windows → focused Discord → typed message.",
         "answer": "Done! I listed the open windows, switched to Discord, and typed 'hello everyone'. Press Enter to send the message."},
    ]))

    examples.append(_make_multi_step("Search for the current Bitcoin price and tell me", [
        {"thought": "Simple 2-step task: 1) search for Bitcoin price, 2) report. Starting step 1.",
         "action": "web_search", "action_input": {"query": "Bitcoin price today USD"},
         "observation": "Results:\n1. \"Bitcoin Price: $43,521.34 USD (+2.3% today)\""},
        {"final_thought": "Step 1 done with result. I have all the information needed to answer.",
         "answer": "Bitcoin is currently priced at $43,521.34 USD, up 2.3% today."},
    ]))

    examples.append(_make_multi_step("Open Chrome, go to github.com, and look at the screen", [
        {"thought": "3-step task: 1) open Chrome with github.com, 2) wait for it to load, 3) look at screen. Step 1: launch Chrome with GitHub URL.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "chrome https://github.com"},
         "observation": "Started: chrome https://github.com"},
        {"thought": "Step 1 done — Chrome launched with GitHub. Step 2: wait a moment for the page to load.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 2.0},
         "observation": "Waited 2.0 seconds"},
        {"thought": "Step 2 done — waited for page load. Step 3: look at the screen to describe what we see.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Chrome showing GitHub homepage. Navigation bar at top with 'Product', 'Solutions', 'Open Source', 'Pricing'. Center shows 'Let's build from here' hero text with sign-up form."},
        {"final_thought": "All 3 steps complete. I can describe the screen to the user.",
         "answer": "I opened GitHub in Chrome. The page shows the GitHub homepage with the 'Let's build from here' hero section, navigation links for Product, Solutions, Open Source, and Pricing, and a sign-up form."},
    ]))

    # ---- More examples with varying step counts ----
    examples.append(_make_multi_step("Find out what time it is in Tokyo and London", [
        {"thought": "The user wants time in two cities. I'll search for both. Step 1: search for current time.",
         "action": "web_search", "action_input": {"query": "current time in Tokyo and London"},
         "observation": "Results:\n1. \"Tokyo: 2:30 AM JST (Tuesday), London: 5:30 PM GMT (Monday)\""},
        {"final_thought": "Step 1 done — I have both times. Can answer directly.",
         "answer": "Current times:\n- Tokyo: 2:30 AM JST (Tuesday)\n- London: 5:30 PM GMT (Monday)"},
    ]))

    examples.append(_make_multi_step("Close Notepad and open VS Code", [
        {"thought": "2-step task: 1) close Notepad, 2) open VS Code. Starting step 1.",
         "action": "window_control", "action_input": {"action": "close", "title": "Notepad"},
         "observation": "Closed window: Notepad"},
        {"thought": "Step 1 done — Notepad closed. Step 2: open VS Code.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "code"},
         "observation": "Started: C:\\Users\\treyd\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe"},
        {"final_thought": "Both steps done: closed Notepad, opened VS Code.",
         "answer": "Done! I closed Notepad and opened VS Code."},
    ]))

    examples.append(_make_multi_step("Mute the volume, open Discord, and type 'brb'", [
        {"thought": "3-step task: 1) mute volume, 2) open Discord, 3) type message. Starting step 1.",
         "action": "audio_control", "action_input": {"action": "mute"},
         "observation": "Volume muted."},
        {"thought": "Step 1 done — volume muted. Step 2: open Discord.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "discord"},
         "observation": "Started: C:\\Users\\treyd\\AppData\\Local\\Discord\\Update.exe"},
        {"thought": "Step 2 done — Discord opening. Step 3: I need to wait for Discord to load, then type. Let me wait.",
         "action": "screen_interact", "action_input": {"action": "wait", "seconds": 3.0},
         "observation": "Waited 3.0 seconds"},
        {"thought": "Waited for Discord to load. Now I'll type 'brb'.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "brb"},
         "observation": "Typed: brb"},
        {"final_thought": "All steps complete: muted → opened Discord → typed 'brb'.",
         "answer": "Done! I muted the volume, opened Discord, and typed 'brb'. Press Enter to send it."},
    ]))

    examples.append(_make_multi_step("Search for the best pizza places near me and open the first result", [
        {"thought": "2-step task: 1) search for pizza places, 2) open first result. Starting step 1.",
         "action": "web_search", "action_input": {"query": "best pizza places near me"},
         "observation": "Results:\n1. \"Joe's Pizza - 4.8 stars\" - https://maps.google.com/place/joes-pizza\n2. \"Tony's Pizzeria - 4.6 stars\""},
        {"thought": "Step 1 done — found results. First result is Joe's Pizza. Step 2: open it in Chrome.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "chrome https://maps.google.com/place/joes-pizza"},
         "observation": "Started: chrome https://maps.google.com/place/joes-pizza"},
        {"final_thought": "Both steps done: searched → opened top result.",
         "answer": "I found Joe's Pizza (4.8 stars) as the top result and opened it in Chrome on Google Maps."},
    ]))

    # ---- Examples specifically showing PROGRESS SO FAR in context ----
    examples.append(_make_multi_step("Look up how to take a screenshot on Windows, summarize it, and save to a file", [
        {"thought": "3-step task: 1) search for screenshot instructions, 2) summarize, 3) save. Step 1.",
         "action": "web_search", "action_input": {"query": "how to take screenshot Windows 11"},
         "observation": "Results:\n1. \"4 Ways to Screenshot on Windows 11: Win+Shift+S (Snipping Tool), Print Screen, Win+Print Screen, Game Bar (Win+G)\""},
        {"thought": "PROGRESS SO FAR: Step 1 done — found 4 methods. Step 2 is summarize (can do mentally). Step 3: save to file.",
         "action": "file_write", "action_input": {"path": "C:\\Users\\treyd\\Desktop\\screenshot_tips.txt", "content": "How to Take Screenshots on Windows 11\n\n1. Win+Shift+S — Snipping Tool (select region)\n2. Print Screen — Full screen to clipboard\n3. Win+Print Screen — Save full screen to Pictures\\Screenshots\n4. Win+G — Game Bar screenshots and recording"},
         "observation": "File written: C:\\Users\\treyd\\Desktop\\screenshot_tips.txt"},
        {"final_thought": "PROGRESS: All 3 steps complete — searched, summarized, saved to file.",
         "answer": "Here are 4 ways to take screenshots on Windows 11:\n1. Win+Shift+S — Snipping Tool\n2. Print Screen — full screen to clipboard\n3. Win+Print Screen — save to Pictures\n4. Win+G — Game Bar\n\nI also saved these tips to 'screenshot_tips.txt' on your Desktop."},
    ]))

    # More 2-step plan tracking
    for user_msg, search_query, search_result, url, final_answer in [
        ("Find a React tutorial and open it",
         "React tutorial for beginners",
         "1. \"React Tutorial - W3Schools\" - https://www.w3schools.com/react/",
         "chrome https://www.w3schools.com/react/",
         "I found and opened the W3Schools React tutorial in Chrome."),
        ("Search for the latest Python version and tell me",
         "latest Python version 2025",
         "1. \"Python 3.13.1 is the latest stable release\"",
         None,
         "The latest stable Python version is 3.13.1."),
        ("Look up Rust programming language docs and open them",
         "Rust programming language official documentation",
         "1. \"The Rust Programming Language\" - https://doc.rust-lang.org/book/",
         "chrome https://doc.rust-lang.org/book/",
         "I opened The Rust Programming Language book in Chrome."),
        ("Find a free VPN and open the download page",
         "best free VPN download",
         "1. \"ProtonVPN Free\" - https://protonvpn.com/free-vpn",
         "chrome https://protonvpn.com/free-vpn",
         "I found ProtonVPN (free tier available) and opened the download page in Chrome."),
    ]:
        steps = [
            {"thought": f"Step 1 of {'1' if url is None else '2'}: search for the information.",
             "action": "web_search", "action_input": {"query": search_query},
             "observation": f"Results:\n{search_result}"},
        ]
        if url:
            steps.append({
                "thought": f"Step 1 done. Step 2: open the URL in Chrome.",
                "action": "system_control", "action_input": {"action": "start_program", "target": url},
                "observation": f"Started: {url}",
            })
        steps.append({
            "final_thought": "All steps complete." if url else "Step 1 done — I have the answer.",
            "answer": final_answer,
        })
        examples.append(_make_multi_step(user_msg, steps))

    # ---- Failure recovery with plan tracking ----
    examples.append(_make_multi_step("Open Telegram and send a message", [
        {"thought": "2-step task: 1) open Telegram, 2) type a message. Starting step 1.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "telegram"},
         "observation": "Error: Failed to start 'telegram': The system cannot find the file specified."},
        {"thought": "Step 1 failed — Telegram is not installed. I need to adapt the plan. I'll let the user know.",
         "answer": "Telegram doesn't appear to be installed on your system. Would you like me to:\n1. Open Telegram Web in Chrome\n2. Help you install the Telegram desktop app\n3. Open Discord (which is installed) instead?"},
    ]))

    examples.append(_make_multi_step("Maximize the Chrome window and take a screenshot", [
        {"thought": "2-step task: 1) maximize Chrome, 2) screenshot. Starting step 1.",
         "action": "window_control", "action_input": {"action": "maximize", "title": "Chrome"},
         "observation": "Error: No window found with title matching 'Chrome'."},
        {"thought": "Step 1 failed — Chrome isn't open. I need to adapt: open Chrome first, then maximize, then screenshot.",
         "action": "system_control", "action_input": {"action": "start_program", "target": "chrome"},
         "observation": "Started: chrome"},
        {"thought": "Adapted plan: Chrome is now open. Retry step 1: maximize.",
         "action": "window_control", "action_input": {"action": "maximize", "title": "Chrome"},
         "observation": "Maximized: Google Chrome"},
        {"thought": "Step 1 done (after adaptation). Step 2: take screenshot.",
         "action": "screen_capture", "action_input": {},
         "observation": "Screenshot captured: C:\\Users\\treyd\\AppData\\Local\\Temp\\screenshot.png"},
        {"final_thought": "Plan adapted and completed: opened Chrome → maximized → screenshot taken.",
         "answer": "Chrome wasn't open so I launched it first, then maximized the window and took a screenshot."},
    ]))

    return examples


# =====================================================================
# Phase 3: LOOK-ACT-VERIFY Training Data
# =====================================================================

def _verify_cycle_examples() -> List[dict]:
    """~20 examples teaching the model to interpret [Active window: ...] and [Verified: ...] tags."""
    examples = []

    # ---- click → [Active window: ...] ----
    examples.append(_make_multi_step("Click the Discord icon in the taskbar", [
        {"thought": "I need to find the Discord icon in the taskbar. Let me look at the screen.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Desktop with taskbar at bottom. Pinned apps: Chrome (~400, 1060), Discord (~460, 1060), VS Code (~520, 1060), Spotify (~580, 1060)."},
        {"thought": "I see Discord at approximately (460, 1060) in the taskbar. I'll click it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 460, "y": 1060},
         "observation": "Clicked at (460, 1060). [Active window: Discord]"},
        {"final_thought": "The active window is now Discord, confirming my click worked. Task complete.",
         "answer": "I clicked the Discord icon in the taskbar. Discord is now the active window."},
    ]))

    examples.append(_make_multi_step("Click the Chrome icon to switch to it", [
        {"thought": "I need to find Chrome in the taskbar or on screen.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): VS Code is active. Taskbar at bottom with Chrome (~400, 1060)."},
        {"thought": "I see Chrome at (400, 1060) in the taskbar. I'll click to switch to it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 400, "y": 1060},
         "observation": "Clicked at (400, 1060). [Active window: Google Chrome]"},
        {"final_thought": "The active window changed to Google Chrome, confirming the switch worked.",
         "answer": "I clicked Chrome in the taskbar. Chrome is now the active window."},
    ]))

    # ---- type → [Active window: ...] ----
    examples.append(_make_multi_step("Type 'test message' in the chat", [
        {"thought": "I need to see where the chat input is. Let me look at the screen.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Discord is open with a chat channel. Message input box at bottom (~960, 1000)."},
        {"thought": "I see the message input at (960, 1000). I'll click it and type.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 960, "y": 1000},
         "observation": "Clicked at (960, 1000). [Active window: Discord]"},
        {"thought": "Active window is still Discord, good. Now I'll type the message.",
         "action": "screen_interact", "action_input": {"action": "type", "text": "test message"},
         "observation": "Typed: test message. [Active window: Discord]"},
        {"final_thought": "Typed the message and the active window is still Discord, confirming I typed in the right place.",
         "answer": "I typed 'test message' in the Discord chat. Press Enter to send it."},
    ]))

    # ---- scroll → [Active window: unchanged] ----
    examples.append(_make_example(
        "Scroll down in the browser",
        "I'll scroll down. The browser should remain active.",
        "screen_interact", {"action": "scroll", "clicks": -5},
        "Scrolled down 5 clicks. [Active window: Google Chrome]",
        "I scrolled down in Chrome.",
    ))

    examples.append(_make_example(
        "Scroll up in VS Code",
        "I'll scroll up to see earlier code.",
        "screen_interact", {"action": "scroll", "clicks": 3},
        "Scrolled up 3 clicks. [Active window: Visual Studio Code]",
        "I scrolled up in VS Code.",
    ))

    # ---- window_control close → [Verified: window is closed] ----
    examples.append(_make_example(
        "Close the Notepad window",
        "I'll use window_control to close Notepad.",
        "window_control", {"action": "close", "title": "Notepad"},
        "Closed window: Notepad. [Verified: 'Notepad' window is closed]",
        "I closed the Notepad window. It has been verified as closed.",
    ))

    examples.append(_make_example(
        "Close Chrome",
        "I'll close the Chrome window.",
        "window_control", {"action": "close", "title": "Chrome"},
        "Closed window: Chrome. [Verified: 'Chrome' window is closed]",
        "I closed the Chrome window. Verified it's no longer open.",
    ))

    # ---- window_control focus → [Active window: ...] ----
    examples.append(_make_example(
        "Focus the VS Code window",
        "I'll bring VS Code to the foreground.",
        "window_control", {"action": "focus", "title": "VS Code"},
        "Focused window: Visual Studio Code. [Active window: Visual Studio Code]",
        "VS Code is now the active window.",
    ))

    examples.append(_make_example(
        "Switch to the Discord window",
        "I'll focus Discord to bring it to the front.",
        "window_control", {"action": "focus", "title": "Discord"},
        "Focused window: Discord. [Active window: Discord]",
        "Discord is now the active window.",
    ))

    # ---- window_control maximize/minimize → [Verified: state changed] ----
    examples.append(_make_example(
        "Maximize the Chrome window",
        "I'll maximize Chrome to fill the screen.",
        "window_control", {"action": "maximize", "title": "Chrome"},
        "Maximized: Google Chrome. [Verified: 'Chrome' window state changed]",
        "I maximized the Chrome window.",
    ))

    examples.append(_make_example(
        "Minimize Discord",
        "I'll minimize Discord to the taskbar.",
        "window_control", {"action": "minimize", "title": "Discord"},
        "Minimized: Discord. [Verified: 'Discord' window state changed]",
        "I minimized Discord to the taskbar.",
    ))

    # ---- snap → [Verified: state changed] ----
    examples.append(_make_example(
        "Snap Chrome to the left half of the screen",
        "I'll snap Chrome to the left using window_control.",
        "window_control", {"action": "snap_left", "title": "Chrome"},
        "Snapped Chrome to left. [Verified: 'Chrome' window state changed]",
        "I snapped Chrome to the left half of the screen.",
    ))

    # ---- hotkey → [Active window: ...] ----
    examples.append(_make_example(
        "Press Alt+Tab to switch windows",
        "Alt+Tab cycles through windows.",
        "screen_interact", {"action": "hotkey", "keys": "alt+tab"},
        "Pressed: alt+tab. [Active window: Discord]",
        "I pressed Alt+Tab. The active window is now Discord.",
    ))

    # ---- Multi-step with verification references in THOUGHTs ----
    examples.append(_make_multi_step("Click on the VS Code icon and open a new file", [
        {"thought": "I need to find VS Code on screen. Let me look.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Desktop with taskbar. VS Code at (~520, 1060)."},
        {"thought": "I see VS Code at (520, 1060). I'll click it.",
         "action": "screen_interact", "action_input": {"action": "click", "x": 520, "y": 1060},
         "observation": "Clicked at (520, 1060). [Active window: Visual Studio Code]"},
        {"thought": "The verification shows active window is Visual Studio Code — my click worked. Now I'll use Ctrl+N to create a new file.",
         "action": "screen_interact", "action_input": {"action": "hotkey", "keys": "ctrl+n"},
         "observation": "Pressed: ctrl+n. [Active window: Visual Studio Code]"},
        {"final_thought": "VS Code is still active after Ctrl+N, which means the new file was created in VS Code as expected.",
         "answer": "I clicked VS Code in the taskbar and created a new file with Ctrl+N."},
    ]))

    examples.append(_make_multi_step("Close the File Explorer window and verify it's gone", [
        {"thought": "I need to close File Explorer. I'll use window_control.",
         "action": "window_control", "action_input": {"action": "close", "title": "File Explorer"},
         "observation": "Closed window: File Explorer. [Verified: 'File Explorer' window is closed]"},
        {"final_thought": "The verification confirms File Explorer is closed. No need for additional checking.",
         "answer": "I closed File Explorer. The system verified that the window is no longer open."},
    ]))

    examples.append(_make_multi_step("Snap VS Code to the left and Chrome to the right", [
        {"thought": "2-step task: 1) snap VS Code left, 2) snap Chrome right. Starting step 1.",
         "action": "window_control", "action_input": {"action": "snap_left", "title": "VS Code"},
         "observation": "Snapped VS Code to left. [Verified: 'VS Code' window state changed]"},
        {"thought": "Step 1 verified — VS Code is snapped left. Step 2: snap Chrome right.",
         "action": "window_control", "action_input": {"action": "snap_right", "title": "Chrome"},
         "observation": "Snapped Chrome to right. [Verified: 'Chrome' window state changed]"},
        {"final_thought": "Both windows verified: VS Code left, Chrome right. Side-by-side layout achieved.",
         "answer": "I snapped VS Code to the left and Chrome to the right in a side-by-side layout."},
    ]))

    # ---- drag → [Active window: ...] ----
    examples.append(_make_multi_step("Drag the file to the trash", [
        {"thought": "I need to see the screen to find the file and Recycle Bin.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Desktop with 'old_notes.txt' at (80, 200) and Recycle Bin at (80, 980)."},
        {"thought": "I see the file at (80, 200) and Recycle Bin at (80, 980). I'll drag between them.",
         "action": "screen_interact", "action_input": {"action": "drag", "x": 80, "y": 200, "x2": 80, "y2": 980},
         "observation": "Dragged from (80, 200) to (80, 980). [Active window: Desktop]"},
        {"final_thought": "The drag completed and the active window is Desktop, which is expected. The file should be in the Recycle Bin now.",
         "answer": "I dragged 'old_notes.txt' to the Recycle Bin."},
    ]))

    # ---- double_click → verification ----
    examples.append(_make_multi_step("Double-click the Chrome shortcut on the desktop", [
        {"thought": "I need to find the Chrome shortcut on the desktop.",
         "action": "screen_interact", "action_input": {"action": "look"},
         "observation": "Screen (1920x1080): Desktop with shortcuts: Chrome at (80, 200), Steam at (80, 320)."},
        {"thought": "I see Chrome at (80, 200). I'll double-click to open it.",
         "action": "screen_interact", "action_input": {"action": "double_click", "x": 80, "y": 200},
         "observation": "Double-clicked at (80, 200). [Active window: Google Chrome]"},
        {"final_thought": "The active window is now Google Chrome, confirming the double-click successfully launched Chrome.",
         "answer": "I double-clicked the Chrome shortcut and Chrome is now open."},
    ]))

    return examples


# =====================================================================
# Category 12: Execution Path Contrast Examples (~40)
# Teaches the model the DIFFERENCE between similar tasks that use
# different execution paths (search-only vs search+open, open website
# vs launch app, play media vs just search for media info).
# =====================================================================

def _execution_path_contrast_examples() -> List[dict]:
    """Generate examples showing contrasting execution paths."""
    examples = []

    # --- SEARCH ONLY: "search for X" → web_search → ANSWER ---
    examples.append(_make_example(
        "Search for the weather in New York",
        "The user wants information about the weather. I'll search the web for it and report back. "
        "This is a search-only task — no need to open any program or browser.",
        "web_search", {"query": "weather in New York"},
        "Results: 1. New York Weather - 72°F, partly cloudy. High of 78°F, low of 64°F. "
        "Humidity: 55%. Wind: 8 mph. https://weather.com/new-york",
        "The weather in New York is currently 72°F and partly cloudy. "
        "The high today is 78°F with a low of 64°F. Humidity is at 55% with 8 mph winds.",
    ))

    examples.append(_make_example(
        "What is quantum computing?",
        "The user is asking a factual question. I'll search the web for a clear explanation. "
        "This is an information retrieval task — I just need to search and summarize, not open anything.",
        "web_search", {"query": "what is quantum computing"},
        "Results: 1. Quantum computing uses quantum bits (qubits) that can exist in superposition, "
        "enabling parallel computation. Unlike classical bits (0 or 1), qubits can be both simultaneously. "
        "https://en.wikipedia.org/wiki/Quantum_computing",
        "Quantum computing is a type of computation that uses quantum bits (qubits) that can exist "
        "in superposition — meaning they can be both 0 and 1 simultaneously. This enables parallel "
        "processing of many possibilities at once, making quantum computers potentially faster than "
        "classical computers for certain problems.",
    ))

    examples.append(_make_example(
        "Find restaurants near me",
        "The user wants restaurant suggestions. I'll search for nearby restaurants. "
        "This is purely informational — I just need to search and present the results.",
        "web_search", {"query": "restaurants near me"},
        "Results: 1. Joe's Pizza - 4.5 stars - 0.3 miles. 2. Sushi Palace - 4.2 stars - 0.5 miles. "
        "3. Burger King - 3.8 stars - 0.7 miles.",
        "Here are some restaurants near you: 1) Joe's Pizza (4.5 stars, 0.3 miles), "
        "2) Sushi Palace (4.2 stars, 0.5 miles), 3) Burger King (3.8 stars, 0.7 miles).",
    ))

    # --- SEARCH + OPEN URL: "find X and open it" → web_search → system_control ---
    examples.append(_make_multi_step(
        "Find the URL for the song Cradles by Sub Urban on YouTube and open Chrome to that URL",
        [
            {"thought": "The user wants me to find a specific YouTube URL and then open it in Chrome. "
             "This is a two-step task: first search for the URL, then open it. "
             "Step 1: search for the YouTube URL.",
             "action": "web_search",
             "action_input": {"query": "Cradles Sub Urban YouTube"},
             "observation": "Results: 1. Cradles - Sub Urban (Official Music Video) "
             "https://www.youtube.com/watch?v=KBt3hJIA6vM 2. Sub Urban - Cradles Lyrics "
             "https://www.youtube.com/watch?v=abc123"},
            {"thought": "I found the YouTube URL: https://www.youtube.com/watch?v=KBt3hJIA6vM. "
             "Now step 2: open this URL in Chrome using system_control.",
             "action": "system_control",
             "action_input": {"action": "start_program",
                              "target": "chrome https://www.youtube.com/watch?v=KBt3hJIA6vM"},
             "observation": "Started: chrome https://www.youtube.com/watch?v=KBt3hJIA6vM"},
            {"final_thought": "Both steps complete. I searched for the song, found the URL, and opened it in Chrome.",
             "answer": "I found the YouTube URL for Cradles by Sub Urban and opened it in Chrome: "
             "https://www.youtube.com/watch?v=KBt3hJIA6vM"},
        ],
    ))

    examples.append(_make_multi_step(
        "Search for Python documentation and open the first result",
        [
            {"thought": "The user wants me to search AND open. Two steps: "
             "1) web_search for Python docs, 2) open the URL in Chrome.",
             "action": "web_search",
             "action_input": {"query": "Python documentation"},
             "observation": "Results: 1. Python 3.12 Documentation https://docs.python.org/3/ "
             "2. Python Tutorial https://docs.python.org/3/tutorial/"},
            {"thought": "Found the URL: https://docs.python.org/3/. Now I'll open it in Chrome.",
             "action": "system_control",
             "action_input": {"action": "start_program", "target": "chrome https://docs.python.org/3/"},
             "observation": "Started: chrome https://docs.python.org/3/"},
            {"final_thought": "Found and opened the Python documentation in Chrome.",
             "answer": "I found the Python 3.12 documentation and opened it in Chrome: https://docs.python.org/3/"},
        ],
    ))

    examples.append(_make_multi_step(
        "Look up the React.js homepage and open it in Chrome",
        [
            {"thought": "Two-step task: search for React.js homepage URL, then open it. Starting with search.",
             "action": "web_search",
             "action_input": {"query": "React.js official homepage"},
             "observation": "Results: 1. React – A JavaScript library https://react.dev "
             "2. React Documentation https://react.dev/learn"},
            {"thought": "Found React homepage at https://react.dev. Opening in Chrome now.",
             "action": "system_control",
             "action_input": {"action": "start_program", "target": "chrome https://react.dev"},
             "observation": "Started: chrome https://react.dev"},
            {"final_thought": "Searched and opened the React.js homepage.",
             "answer": "I found and opened the React.js homepage in Chrome: https://react.dev"},
        ],
    ))

    # --- PLAY MEDIA: "play X on YouTube" → web_search → system_control ---
    examples.append(_make_multi_step(
        "Play Cradles by Sub Urban on YouTube",
        [
            {"thought": "The user wants to play a song on YouTube. I need to: "
             "1) Search for the YouTube URL, 2) Open it in Chrome so they can hear it. "
             "Let me search first.",
             "action": "web_search",
             "action_input": {"query": "Cradles Sub Urban YouTube"},
             "observation": "Results: 1. Cradles - Sub Urban (Official Music Video) "
             "https://www.youtube.com/watch?v=KBt3hJIA6vM"},
            {"thought": "Found it. Now I'll open this YouTube URL in Chrome so the user can hear the song.",
             "action": "system_control",
             "action_input": {"action": "start_program",
                              "target": "chrome https://www.youtube.com/watch?v=KBt3hJIA6vM"},
             "observation": "Started: chrome https://www.youtube.com/watch?v=KBt3hJIA6vM"},
            {"final_thought": "The song is now playing in Chrome.",
             "answer": "I found Cradles by Sub Urban on YouTube and opened it in Chrome: "
             "https://www.youtube.com/watch?v=KBt3hJIA6vM"},
        ],
    ))

    examples.append(_make_multi_step(
        "Open YouTube and play lo-fi hip hop radio",
        [
            {"thought": "The user wants to play lo-fi hip hop on YouTube. I need to find the specific "
             "YouTube URL first, then open it. Just opening YouTube isn't enough.",
             "action": "web_search",
             "action_input": {"query": "lo-fi hip hop radio YouTube"},
             "observation": "Results: 1. Lofi Girl - beats to relax/study to "
             "https://www.youtube.com/watch?v=jfKfPfyJRdk"},
            {"thought": "Found the lo-fi stream URL. Now open it in Chrome.",
             "action": "system_control",
             "action_input": {"action": "start_program",
                              "target": "chrome https://www.youtube.com/watch?v=jfKfPfyJRdk"},
             "observation": "Started: chrome https://www.youtube.com/watch?v=jfKfPfyJRdk"},
            {"final_thought": "Lo-fi hip hop radio is now playing.",
             "answer": "I found and opened the Lofi Girl lo-fi hip hop radio stream on YouTube."},
        ],
    ))

    examples.append(_make_multi_step(
        "Open Chrome and play the song Cradles by Sub Urban on YouTube",
        [
            {"thought": "The user wants to play a specific song. Even though they said 'open Chrome', "
             "the key task is to play Cradles on YouTube. I need to find the URL first, then open it. "
             "Just opening Chrome without a URL won't help.",
             "action": "web_search",
             "action_input": {"query": "Cradles Sub Urban YouTube"},
             "observation": "Results: 1. Sub Urban - Cradles [Official Music Video] "
             "https://www.youtube.com/watch?v=KBt3hJIA6vM"},
            {"thought": "Got the URL. Now open Chrome with this specific YouTube URL.",
             "action": "system_control",
             "action_input": {"action": "start_program",
                              "target": "chrome https://www.youtube.com/watch?v=KBt3hJIA6vM"},
             "observation": "Started: chrome https://www.youtube.com/watch?v=KBt3hJIA6vM"},
            {"final_thought": "Chrome is open with Cradles playing on YouTube.",
             "answer": "I opened Chrome and started playing Cradles by Sub Urban on YouTube: "
             "https://www.youtube.com/watch?v=KBt3hJIA6vM"},
        ],
    ))

    examples.append(_make_multi_step(
        "Watch cat videos on YouTube",
        [
            {"thought": "The user wants to watch cat videos on YouTube. I'll search for popular cat videos "
             "and open the best result in Chrome.",
             "action": "web_search",
             "action_input": {"query": "cat videos YouTube"},
             "observation": "Results: 1. Funny Cat Videos 2024 Compilation "
             "https://www.youtube.com/watch?v=xyz789"},
            {"thought": "Found a cat video compilation. Opening it in Chrome.",
             "action": "system_control",
             "action_input": {"action": "start_program",
                              "target": "chrome https://www.youtube.com/watch?v=xyz789"},
             "observation": "Started: chrome https://www.youtube.com/watch?v=xyz789"},
            {"final_thought": "Cat videos are now playing in Chrome.",
             "answer": "I found a cat videos compilation and opened it on YouTube in Chrome."},
        ],
    ))

    # --- OPEN WEBSITE DIRECTLY: "open YouTube" → system_control with URL ---
    # Key distinction: NO search needed, just open the known URL directly
    examples.append(_make_example(
        "Open YouTube",
        "The user wants to open YouTube. YouTube is a well-known website — I don't need to search for it. "
        "I'll open Chrome directly with the YouTube URL. IMPORTANT: I must include the URL, "
        "not just 'chrome'.",
        "system_control",
        {"action": "start_program", "target": "chrome https://www.youtube.com"},
        "Started: chrome https://www.youtube.com",
        "I opened YouTube in Chrome.",
    ))

    examples.append(_make_example(
        "Go to google.com",
        "The user wants to navigate to Google. I'll open Chrome with the Google URL directly — "
        "no search needed for a known website.",
        "system_control",
        {"action": "start_program", "target": "chrome https://www.google.com"},
        "Started: chrome https://www.google.com",
        "I opened Google in Chrome.",
    ))

    examples.append(_make_example(
        "Open Reddit",
        "Reddit is a well-known website. I'll open it directly in Chrome with the URL.",
        "system_control",
        {"action": "start_program", "target": "chrome https://www.reddit.com"},
        "Started: chrome https://www.reddit.com",
        "I opened Reddit in Chrome.",
    ))

    examples.append(_make_example(
        "Visit github.com",
        "GitHub is a known website. Opening it directly in Chrome.",
        "system_control",
        {"action": "start_program", "target": "chrome https://github.com"},
        "Started: chrome https://github.com",
        "I opened GitHub in Chrome.",
    ))

    # --- CONTRAST PAIR: "search for YouTube" vs "open YouTube" ---
    # "search for YouTube" = search for info ABOUT YouTube
    examples.append(_make_example(
        "Search for YouTube",
        "The user wants to search for information about YouTube, not open it. "
        "I'll do a web search and report what I find.",
        "web_search", {"query": "YouTube"},
        "Results: 1. YouTube - Share your videos with friends https://www.youtube.com "
        "2. YouTube - Wikipedia https://en.wikipedia.org/wiki/YouTube",
        "YouTube is a video sharing platform at https://www.youtube.com. "
        "It was founded in 2005 and is owned by Google.",
    ))

    # --- CONTRAST PAIR: "play Cradles" (media) vs "search for Cradles" (info) ---
    examples.append(_make_example(
        "Search for information about Cradles by Sub Urban",
        "The user wants information ABOUT the song, not to play it. "
        "I'll search and provide facts — no need to open any URL.",
        "web_search", {"query": "Cradles Sub Urban song info"},
        "Results: 1. Cradles is a song by American artist Sub Urban, released in 2019. "
        "It was part of his debut EP 'Thrill Seeker'. The song went viral on TikTok.",
        "Cradles is a song by Sub Urban (American artist), released in 2019 as part of "
        "his debut EP 'Thrill Seeker'. It went viral on TikTok and has over 600 million "
        "streams on Spotify.",
    ))

    # --- CONTRAST PAIR: "open Discord" (app) vs "open YouTube" (website) ---
    examples.append(_make_example(
        "Open Discord",
        "Discord is a desktop application, not just a website. I should launch the Discord app "
        "using system_control, not open a browser URL.",
        "system_control",
        {"action": "start_program", "target": "Discord"},
        "Started: Discord",
        "I launched Discord.",
    ))

    # --- MULTI-STEP with DIFFERENT same-tool sequences ---
    # web_search → web_search (refine search)
    examples.append(_make_multi_step(
        "Find the best Python IDE and then find its download page",
        [
            {"thought": "Two-step search task. First I'll search for the best Python IDE, "
             "then search for its download page specifically.",
             "action": "web_search",
             "action_input": {"query": "best Python IDE 2024"},
             "observation": "Results: 1. PyCharm by JetBrains - top rated. 2. VS Code with Python extension. "
             "3. Jupyter Notebook for data science."},
            {"thought": "PyCharm is the top result. Now I need to find its download page specifically.",
             "action": "web_search",
             "action_input": {"query": "PyCharm download page"},
             "observation": "Results: 1. Download PyCharm: The Python IDE for Professional Developers "
             "https://www.jetbrains.com/pycharm/download/"},
            {"final_thought": "Found the top IDE and its download page.",
             "answer": "The best Python IDE is PyCharm by JetBrains. You can download it from: "
             "https://www.jetbrains.com/pycharm/download/"},
        ],
    ))

    # system_control → system_control (launch two programs)
    examples.append(_make_multi_step(
        "Open VS Code and then open the terminal",
        [
            {"thought": "The user wants VS Code open and then a terminal. I'll launch VS Code first.",
             "action": "system_control",
             "action_input": {"action": "start_program", "target": "code"},
             "observation": "Started: Visual Studio Code"},
            {"thought": "VS Code is open. Now I'll open the terminal. VS Code has a built-in terminal "
             "I can open with a keyboard shortcut.",
             "action": "screen_interact",
             "action_input": {"action": "hotkey", "keys": "ctrl+`"},
             "observation": "Pressed Ctrl+`. [Active window: Visual Studio Code]"},
            {"final_thought": "VS Code is open with the terminal panel visible.",
             "answer": "I opened VS Code and toggled the integrated terminal with Ctrl+`."},
        ],
    ))

    # web_search → web_fetch (get detailed info from a found URL)
    examples.append(_make_multi_step(
        "Find the latest Python release notes and summarize them",
        [
            {"thought": "I need to find the Python release notes URL first, then fetch the page content.",
             "action": "web_search",
             "action_input": {"query": "Python latest release notes"},
             "observation": "Results: 1. What's New In Python 3.12 "
             "https://docs.python.org/3/whatsnew/3.12.html"},
            {"thought": "Found the release notes URL. Let me fetch the full page content to summarize it.",
             "action": "web_fetch",
             "action_input": {"url": "https://docs.python.org/3/whatsnew/3.12.html"},
             "observation": "Python 3.12 was released October 2023. Key features: improved error messages, "
             "new syntax for type parameters, per-interpreter GIL, improved f-string parsing..."},
            {"final_thought": "I have the release notes content. Let me summarize the key points.",
             "answer": "Python 3.12 key features: 1) Improved error messages with more helpful suggestions, "
             "2) New type parameter syntax (PEP 695), 3) Per-interpreter GIL for better multi-threading, "
             "4) Improved f-string parsing. Released October 2023."},
        ],
    ))

    # --- IMPORTANT CONTRAST: tasks that SOUND similar but have different paths ---

    # "Find X" alone = search only
    examples.append(_make_example(
        "Find information about the Eiffel Tower",
        "The user wants facts about the Eiffel Tower. This is search-only — "
        "they didn't ask me to open anything.",
        "web_search", {"query": "Eiffel Tower facts"},
        "Results: 1. The Eiffel Tower is a wrought-iron lattice tower in Paris, France. "
        "Built 1887-1889. Height: 330m. Most-visited paid monument in the world.",
        "The Eiffel Tower is a wrought-iron lattice tower in Paris, France. It was built "
        "between 1887 and 1889, stands 330 meters tall, and is the most-visited paid "
        "monument in the world.",
    ))

    # "Find X and open it" = search + open
    examples.append(_make_multi_step(
        "Find the Eiffel Tower Wikipedia page and open it",
        [
            {"thought": "The user wants me to find AND open the Wikipedia page. Two steps: "
             "search first, then open the URL.",
             "action": "web_search",
             "action_input": {"query": "Eiffel Tower Wikipedia"},
             "observation": "Results: 1. Eiffel Tower - Wikipedia "
             "https://en.wikipedia.org/wiki/Eiffel_Tower"},
            {"thought": "Found the Wikipedia URL. Now opening it in Chrome.",
             "action": "system_control",
             "action_input": {"action": "start_program",
                              "target": "chrome https://en.wikipedia.org/wiki/Eiffel_Tower"},
             "observation": "Started: chrome https://en.wikipedia.org/wiki/Eiffel_Tower"},
            {"final_thought": "Found and opened the Eiffel Tower Wikipedia page.",
             "answer": "I found and opened the Eiffel Tower Wikipedia page in Chrome."},
        ],
    ))

    # "How to X" = search only (informational)
    examples.append(_make_example(
        "How to make scrambled eggs",
        "The user wants cooking instructions. This is informational — I'll search and provide the steps.",
        "web_search", {"query": "how to make scrambled eggs recipe"},
        "Results: 1. Beat 3 eggs in a bowl. Heat butter in a pan over medium-low heat. "
        "Pour in eggs, let sit 20 seconds, then gently stir with a spatula. Cook until barely set.",
        "Here's how to make scrambled eggs: 1) Beat 3 eggs in a bowl. 2) Heat butter in a pan "
        "over medium-low heat. 3) Pour in eggs, let sit 20 seconds. 4) Gently stir with a spatula. "
        "5) Cook until barely set, then remove from heat.",
    ))

    # "How to X and show me" = search + open tutorial page
    examples.append(_make_multi_step(
        "How to make scrambled eggs and open a video tutorial",
        [
            {"thought": "The user wants instructions AND a video. I'll search for a video tutorial first.",
             "action": "web_search",
             "action_input": {"query": "scrambled eggs video tutorial YouTube"},
             "observation": "Results: 1. Gordon Ramsay's Scrambled Eggs "
             "https://www.youtube.com/watch?v=PUP7U5vTMM0"},
            {"thought": "Found a great tutorial by Gordon Ramsay. Opening it in Chrome.",
             "action": "system_control",
             "action_input": {"action": "start_program",
                              "target": "chrome https://www.youtube.com/watch?v=PUP7U5vTMM0"},
             "observation": "Started: chrome https://www.youtube.com/watch?v=PUP7U5vTMM0"},
            {"final_thought": "Opened the video tutorial.",
             "answer": "I found Gordon Ramsay's scrambled eggs tutorial on YouTube and opened it in Chrome. "
             "Quick steps: beat eggs, heat butter, pour in, gently stir, remove when barely set."},
        ],
    ))

    return examples


# =====================================================================
# Public API
# =====================================================================

def generate_all() -> List[dict]:
    """Generate all computer control training examples (~440 total).

    Returns a list of training example dicts in messages format.
    """
    examples: List[dict] = []
    examples.extend(_screen_interaction_examples())
    examples.extend(_browser_automation_examples())
    examples.extend(_window_management_examples())
    examples.extend(_long_horizon_examples())
    examples.extend(_error_recovery_examples())
    examples.extend(_tool_selection_examples())
    examples.extend(_clipboard_examples())
    examples.extend(_app_discovery_examples())
    examples.extend(_app_aware_launch_examples())
    examples.extend(_plan_tracking_examples())
    examples.extend(_verify_cycle_examples())
    examples.extend(_execution_path_contrast_examples())

    logger.info(
        "Generated %d computer control training examples "
        "(screen:%d browser:%d window:%d multi-step:%d error:%d selection:%d "
        "clipboard:%d app:%d app_aware:%d plan_track:%d verify:%d paths:%d)",
        len(examples),
        len(_screen_interaction_examples()),
        len(_browser_automation_examples()),
        len(_window_management_examples()),
        len(_long_horizon_examples()),
        len(_error_recovery_examples()),
        len(_tool_selection_examples()),
        len(_clipboard_examples()),
        len(_app_discovery_examples()),
        len(_app_aware_launch_examples()),
        len(_plan_tracking_examples()),
        len(_verify_cycle_examples()),
        len(_execution_path_contrast_examples()),
    )
    return examples


def write_training_file(output_dir: str = "./training_data") -> str:
    """Generate examples and write to JSONL file.

    Returns the path to the output file.
    """
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "computer_control.jsonl")

    examples = generate_all()
    with open(output_path, "w", encoding="utf-8") as f:
        for ex in examples:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")

    logger.info("Wrote %d computer control examples to %s", len(examples), output_path)
    return output_path
