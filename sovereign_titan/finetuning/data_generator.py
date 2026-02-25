"""Training data generator for tool-calling / ReAct fine-tuning.

Generates synthetic ReAct-format training examples as JSONL covering:
- All 15+ tools with correct parameter formats
- Program launching via system_control
- Multi-step tasks requiring chained tool calls
- Computer use / browser interaction
- Direct answers (no tool needed)
"""
from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, List, Optional

from sovereign_titan.agents.react import ReActAgent


class ToolTrainingDataGenerator:
    """Produce synthetic ReAct-format training examples as JSONL."""

    def __init__(
        self,
        system_prompt: Optional[str] = None,
        output_dir: str = "./training_data",
        role: Optional[str] = None,
    ):
        if system_prompt:
            self.system_prompt = system_prompt
        elif role:
            from sovereign_titan.agents.prompts import get_role_prompt
            self.system_prompt = get_role_prompt(role).format(
                tools_description=self._default_tools_description(),
                time_context="",
                tool_history_hints="",
                cognitive_context="",
                app_summary="",
            )
        else:
            self.system_prompt = ReActAgent.REACT_SYSTEM_PROMPT.format(
                tools_description=self._default_tools_description(),
                time_context="",
                tool_history_hints="",
                cognitive_context="",
                app_summary="",
            )
        self.output_dir = output_dir
        self.role = role
        self.logger = logging.getLogger("TrainingDataGen")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate_all(self) -> str:
        """Generate all training examples and write to a JSONL file.

        Returns the path to the combined JSONL output file.
        """
        os.makedirs(self.output_dir, exist_ok=True)
        output_path = os.path.join(self.output_dir, "tool_calling.jsonl")

        examples: List[dict] = []
        examples.extend(self._generate_tool_examples())
        examples.extend(self._generate_program_launch_examples())
        examples.extend(self._generate_computer_use_examples())
        examples.extend(self._generate_multi_step_examples())
        examples.extend(self._generate_direct_answer_examples())
        examples.extend(self._generate_computer_control_examples())

        with open(output_path, "w", encoding="utf-8") as f:
            for ex in examples:
                f.write(json.dumps(ex, ensure_ascii=False) + "\n")

        self.logger.info("Wrote %d training examples to %s", len(examples), output_path)
        return output_path

    def _generate_computer_control_examples(self) -> List[dict]:
        """Generate ~300 computer control examples covering screen interaction,
        browser automation, window management, clipboard, and app discovery."""
        try:
            from sovereign_titan.finetuning.computer_control_generator import generate_all
            return generate_all()
        except Exception as exc:
            self.logger.warning("Computer control generator failed: %s", exc)
            return []

    # ------------------------------------------------------------------
    # Example builders
    # ------------------------------------------------------------------

    def _make_example(
        self,
        user_msg: str,
        thought: str,
        action: str,
        action_input: dict,
        observation: str,
        answer: str,
    ) -> dict:
        """Single tool-call example using proper multi-turn format.

        Turn 1 (assistant): THOUGHT + ACTION + ACTION_INPUT — model STOPS here.
        Turn 2 (user):      OBSERVATION provided by the system.
        Turn 3 (assistant): THOUGHT + ANSWER.

        This teaches the model to stop after ACTION_INPUT and wait for
        the real observation instead of hallucinating one.
        """
        return {
            "messages": [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": (
                    f"THOUGHT: {thought}\n"
                    f"ACTION: {action}\n"
                    f"ACTION_INPUT: {json.dumps(action_input)}"
                )},
                {"role": "user", "content": f"OBSERVATION: {observation}"},
                {"role": "assistant", "content": (
                    f"THOUGHT: I have the result.\n"
                    f"ANSWER: {answer}"
                )},
            ]
        }

    def _make_direct_example(self, user_msg: str, thought: str, answer: str) -> dict:
        """Direct answer example (no tool call)."""
        assistant_content = f"THOUGHT: {thought}\nANSWER: {answer}"
        return {
            "messages": [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": assistant_content},
            ]
        }

    def _make_multi_step_example(self, user_msg: str, steps: List[dict]) -> dict:
        """Multi-step ReAct chain with 2+ tool calls using multi-turn format.

        Each tool call becomes its own assistant/user turn pair:
          assistant: THOUGHT + ACTION + ACTION_INPUT  (model stops)
          user:      OBSERVATION                       (system provides)
        Final step:
          assistant: THOUGHT + ANSWER

        Each step dict: {thought, action, action_input, observation}
        The last step should have an ``answer`` key.
        """
        messages: List[dict] = [
            {"role": "system", "content": self.system_prompt},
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
                final_thought = step.get('final_thought', 'I have all the information needed.')
                messages.append({"role": "assistant", "content": (
                    f"THOUGHT: {final_thought}\n"
                    f"ANSWER: {step['answer']}"
                )})

        return {"messages": messages}

    # ------------------------------------------------------------------
    # A. Tool calling examples (~20-30 per tool)
    # ------------------------------------------------------------------

    def _generate_tool_examples(self) -> List[dict]:
        examples: List[dict] = []
        examples.extend(self._tool_system_control())
        examples.extend(self._tool_shell())
        examples.extend(self._tool_web_search())
        examples.extend(self._tool_web_fetch())
        examples.extend(self._tool_file_read())
        examples.extend(self._tool_file_write())
        examples.extend(self._tool_file_delete())
        examples.extend(self._tool_calculator())
        examples.extend(self._tool_code_execute())
        examples.extend(self._tool_memory_search())
        examples.extend(self._tool_system_map())
        examples.extend(self._tool_audio_control())
        examples.extend(self._tool_software_control())
        examples.extend(self._tool_screen_capture())
        examples.extend(self._tool_container_control())
        examples.extend(self._tool_alternative_phrasings())
        return examples

    def _tool_alternative_phrasings(self) -> List[dict]:
        """Additional varied phrasings to reinforce tool selection patterns."""
        items = [
            # system_control alternatives
            ("Can you start up Notepad for me?", "The user wants Notepad opened.", "system_control",
             {"action": "start_program", "target": "notepad"},
             "Started notepad (PID 4444)", "Notepad is now open."),
            ("I need Chrome open", "The user needs Chrome.", "system_control",
             {"action": "start_program", "target": "chrome"},
             "Started chrome (PID 5555)", "Chrome is now open."),
            ("Fire up VS Code", "Informal request to open VS Code.", "system_control",
             {"action": "start_program", "target": "code"},
             "Started code (PID 6666)", "VS Code is now running."),
            ("Please close Chrome for me", "The user wants Chrome terminated.", "system_control",
             {"action": "kill_process", "target": "chrome"},
             "Killed chrome", "Chrome has been closed."),
            ("Shut down Spotify", "The user wants Spotify stopped.", "system_control",
             {"action": "kill_process", "target": "spotify"},
             "Killed spotify", "Spotify has been closed."),
            ("End the Discord process", "The user wants Discord killed.", "system_control",
             {"action": "kill_process", "target": "discord"},
             "Killed discord", "Discord has been terminated."),
            ("Restart the audio service", "The user wants to restart Windows Audio.", "system_control",
             {"action": "restart_service", "target": "Audiosrv"},
             "Restarted service Audiosrv", "The Windows Audio service has been restarted."),
            ("Stop the Windows Update service", "The user wants Windows Update stopped.", "system_control",
             {"action": "stop_service", "target": "wuauserv"},
             "Stopped service wuauserv", "Windows Update service has been stopped."),
            # shell alternatives
            ("What files are in this folder?", "The user wants directory listing.", "shell",
             {"command": "Get-ChildItem"},
             "file1.py\nfile2.txt\nfolder1\\", "Here are the files:\n- file1.py\n- file2.txt\n- folder1/"),
            ("Show me the current directory", "The user wants the working directory.", "shell",
             {"command": "Get-Location"},
             "C:\\Users\\treyd\\Projects", "Your current directory is C:\\Users\\treyd\\Projects."),
            ("How much free space do I have?", "The user wants disk space info.", "shell",
             {"command": "Get-PSDrive C | Select-Object @{N='Free(GB)';E={[math]::Round($_.Free/1GB,2)}}"},
             "Free(GB): 265.5", "You have 265.5 GB of free space on your C: drive."),
            ("What's my username?", "The user wants their Windows username.", "shell",
             {"command": "$env:USERNAME"},
             "treyd", "Your Windows username is treyd."),
            ("Show me network adapter info", "The user wants network details.", "shell",
             {"command": "Get-NetAdapter | Select-Object Name, Status, LinkSpeed"},
             "Wi-Fi    Up  866 Mbps\nEthernet Up  1 Gbps", "Your network adapters:\n- Wi-Fi: Up, 866 Mbps\n- Ethernet: Up, 1 Gbps"),
            ("Check if Node.js is installed", "The user wants to check for Node.", "shell",
             {"command": "node --version"},
             "v20.10.0", "Node.js v20.10.0 is installed."),
            ("Who is logged into this computer?", "The user wants login info.", "shell",
             {"command": "query user 2>$null; if (-not $?) { whoami }"},
             "treyd", "The logged-in user is treyd."),
            ("Show the last 5 modified files", "The user wants recently changed files.", "shell",
             {"command": "Get-ChildItem -File -Recurse -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 5 Name, LastWriteTime"},
             "main.py  2025-01-15 14:30\nconfig.json  2025-01-15 14:25", "Recently modified files:\n1. main.py - Jan 15, 2:30 PM\n2. config.json - Jan 15, 2:25 PM"),
            # web_search alternatives
            ("Google something for me: best laptop 2025", "The user wants a web search.", "web_search",
             {"query": "best laptop 2025", "max_results": 5},
             "1. MacBook Pro M4\n2. Dell XPS 16\n3. ThinkPad X1 Carbon", "Top laptops for 2025:\n1. MacBook Pro M4\n2. Dell XPS 16\n3. ThinkPad X1 Carbon"),
            ("I need to look something up online about Docker networking", "The user wants to search.", "web_search",
             {"query": "Docker networking tutorial guide", "max_results": 5},
             "1. Docker Networking Overview - docs.docker.com\n2. Docker Network Types Explained", "Docker networking resources:\n1. Official Docker Networking docs\n2. Docker Network Types Explained"),
            ("Can you search for how to center a div in CSS?", "The user wants CSS help.", "web_search",
             {"query": "how to center a div in CSS", "max_results": 5},
             "1. Flexbox: display: flex; justify-content: center; align-items: center;\n2. Grid: display: grid; place-items: center;", "To center a div in CSS:\n\n**Flexbox (recommended):**\n```css\ndisplay: flex;\njustify-content: center;\nalign-items: center;\n```\n\n**Grid:**\n```css\ndisplay: grid;\nplace-items: center;\n```"),
            # web_fetch alternatives
            ("Grab the content from https://httpbin.org/json", "The user wants to fetch JSON from a URL.", "web_fetch",
             {"url": "https://httpbin.org/json"},
             '{"slideshow": {"title": "Sample Slide Show"}}', "The URL returned JSON data with a slideshow titled 'Sample Slide Show'."),
            ("Pull up this webpage: https://example.org", "The user wants page content.", "web_fetch",
             {"url": "https://example.org"},
             "Example Domain - This domain is for use in illustrative examples.", "The page at example.org says: 'This domain is for use in illustrative examples.'"),
            # file operations alternatives
            ("What does the settings file say?", "The user wants to read a settings file.", "file_read",
             {"path": "settings.json"},
             '{"theme": "dark", "font_size": 14}', "Settings file contents:\n- theme: dark\n- font_size: 14"),
            ("Show me what's inside main.py", "The user wants to see a Python file.", "file_read",
             {"path": "main.py"},
             "import os\n\ndef main():\n    print('Hello')\n\nif __name__ == '__main__':\n    main()", "Contents of main.py:\n```python\nimport os\n\ndef main():\n    print('Hello')\n```"),
            ("Make a new file called script.sh with echo hello", "The user wants to create a shell script.", "file_write",
             {"path": "script.sh", "content": "#!/bin/bash\necho 'hello'", "mode": "write"},
             "Written 28 bytes to script.sh", "Created script.sh with a hello world bash script."),
            ("Write these notes to a file: Remember to buy milk", "The user wants to save notes.", "file_write",
             {"path": "notes.txt", "content": "Remember to buy milk", "mode": "write"},
             "Written 20 bytes to notes.txt", "Saved your notes to notes.txt."),
            ("Get rid of old_data.csv", "The user wants to delete a file.", "file_delete",
             {"path": "old_data.csv"},
             "Deleted old_data.csv", "old_data.csv has been deleted."),
            ("Erase the output directory", "The user wants to remove a folder.", "file_delete",
             {"path": "output/", "recursive": True},
             "Deleted output/ and all contents", "The output directory has been removed."),
            # calculator alternatives
            ("What's 500 minus 327?", "The user wants subtraction.", "calculator",
             {"expression": "500 - 327"},
             "173", "500 minus 327 equals 173."),
            ("Calculate 18 squared", "The user wants an exponent.", "calculator",
             {"expression": "18 ** 2"},
             "324", "18 squared is 324."),
            ("How much is 45 plus 67 plus 89?", "The user wants addition.", "calculator",
             {"expression": "45 + 67 + 89"},
             "201", "45 + 67 + 89 = 201."),
            ("What's 10 percent of 250?", "The user wants a percentage.", "calculator",
             {"expression": "250 * 0.10"},
             "25.0", "10% of 250 is 25."),
            # code_execute alternatives
            ("Execute this code: for i in range(5): print(i)", "The user wants to run Python code.", "code_execute",
             {"code": "for i in range(5):\n    print(i)"},
             "0\n1\n2\n3\n4", "Output:\n0\n1\n2\n3\n4"),
            ("Write and run a function that reverses a list", "The user wants code execution.", "code_execute",
             {"code": "def reverse_list(lst):\n    return lst[::-1]\n\nprint(reverse_list([1, 2, 3, 4, 5]))"},
             "[5, 4, 3, 2, 1]", "The reversed list is [5, 4, 3, 2, 1]."),
            ("Test this regex pattern: r'\\d+' on 'abc123def456'", "The user wants regex testing.", "code_execute",
             {"code": "import re\nresult = re.findall(r'\\d+', 'abc123def456')\nprint(result)"},
             "['123', '456']", "The regex found two matches: ['123', '456']."),
            # memory_search alternatives
            ("Have we discussed Python before?", "The user wants to recall past conversations.", "memory_search",
             {"query": "Python discussion programming"},
             "Found: Discussed Python best practices and virtual environments", "Yes, we previously discussed Python best practices and virtual environments."),
            ("What files did I ask you to create?", "The user wants creation history.", "memory_search",
             {"query": "file create write new"},
             "Found: Created todo.txt, config.json, and hello.py", "You asked me to create:\n- todo.txt\n- config.json\n- hello.py"),
            # system_map alternatives
            ("Tell me about my computer", "The user wants a system overview.", "system_map",
             {"query_type": "summary"},
             "Windows 11, AMD Ryzen 7 5800X, 32GB RAM, AMD Radeon RX 7600, 1TB NVMe", "Your computer:\n- OS: Windows 11\n- CPU: AMD Ryzen 7 5800X (8 cores)\n- RAM: 32 GB\n- GPU: AMD Radeon RX 7600\n- Storage: 1TB NVMe SSD"),
            ("What apps are running?", "The user wants running applications.", "system_map",
             {"query_type": "processes"},
             "chrome, code, explorer, discord, steam", "Running apps:\n- Chrome\n- VS Code\n- File Explorer\n- Discord\n- Steam"),
            # audio_control alternatives
            ("Make it louder", "The user wants increased volume.", "audio_control",
             {"action": "set_volume", "value": 80},
             "Volume set to 80%", "Volume increased to 80%."),
            ("Silence the speakers", "The user wants to mute.", "audio_control",
             {"action": "mute"},
             "Audio muted", "Speakers have been muted."),
            ("Announce: Meeting starts in 5 minutes", "The user wants TTS.", "audio_control",
             {"action": "speak", "value": "Meeting starts in 5 minutes"},
             "Speaking: Meeting starts in 5 minutes", "I've announced: 'Meeting starts in 5 minutes'."),
            # software_control alternatives
            ("Get me the latest version of Python", "The user wants to install/update Python.", "software_control",
             {"action": "install", "package": "python"},
             "Installing Python... Done. Version 3.12.1", "Python 3.12.1 has been installed."),
            ("Remove VLC from my computer", "The user wants to uninstall VLC.", "software_control",
             {"action": "uninstall", "package": "vlc"},
             "Uninstalled VLC", "VLC has been uninstalled."),
            ("Is there a package called htop?", "The user wants to search packages.", "software_control",
             {"action": "search", "package": "htop"},
             "Found: htop - interactive process viewer", "Found htop - it's an interactive process viewer for monitoring system resources."),
            # screen_capture alternatives
            ("Snap a screenshot for me", "The user wants a screenshot.", "screen_capture",
             {"region": "full"},
             "Screenshot saved to screenshot_020.png", "Screenshot taken and saved."),
            ("Capture just the active window", "The user wants window capture.", "screen_capture",
             {"region": "active_window"},
             "Screenshot of active window saved", "Captured the active window."),
            # container_control alternatives
            ("Show me my Docker containers", "The user wants Docker info.", "container_control",
             {"action": "list"},
             "nginx (running), redis (stopped), postgres (running)", "Docker containers:\n- nginx: running\n- redis: stopped\n- postgres: running"),
            ("Spin up a new redis container", "The user wants to start Redis.", "container_control",
             {"action": "run", "target": "redis:latest"},
             "Created redis container (xyz789)", "Redis container is now running."),
            ("Kill the postgres container", "The user wants to stop a container.", "container_control",
             {"action": "stop", "target": "postgres"},
             "Stopped postgres container", "PostgreSQL container has been stopped."),
        ]
        return [self._make_example(*args) for args in items]

    def _tool_system_control(self) -> List[dict]:
        """system_control examples: start_program, kill_process, services."""
        items = [
            # start_program
            ("Open Notepad", "The user wants to open Notepad.", "system_control",
             {"action": "start_program", "target": "notepad"},
             "Started notepad (PID 1234)", "Notepad is now open."),
            ("Launch Google Chrome", "The user wants to launch Chrome browser.", "system_control",
             {"action": "start_program", "target": "chrome"},
             "Started chrome (PID 5678)", "Google Chrome is now open."),
            ("Start Spotify", "The user wants to open Spotify.", "system_control",
             {"action": "start_program", "target": "spotify"},
             "Started spotify (PID 9012)", "Spotify is now running."),
            ("Open the calculator", "The user wants the Windows Calculator app.", "system_control",
             {"action": "start_program", "target": "calc"},
             "Started calc (PID 3456)", "Calculator is now open."),
            ("Open File Explorer", "The user wants to open Windows File Explorer.", "system_control",
             {"action": "start_program", "target": "explorer"},
             "Started explorer (PID 7890)", "File Explorer is now open."),
            ("Open Task Manager", "The user wants Task Manager.", "system_control",
             {"action": "start_program", "target": "taskmgr"},
             "Started taskmgr (PID 2345)", "Task Manager is now open."),
            ("Launch VS Code", "The user wants to open Visual Studio Code.", "system_control",
             {"action": "start_program", "target": "code"},
             "Started code (PID 6789)", "VS Code is now open."),
            ("Open Paint", "The user wants Microsoft Paint.", "system_control",
             {"action": "start_program", "target": "mspaint"},
             "Started mspaint (PID 1111)", "Paint is now open."),
            ("Start Discord", "The user wants to open Discord.", "system_control",
             {"action": "start_program", "target": "discord"},
             "Started discord (PID 2222)", "Discord is now running."),
            ("Open Steam", "The user wants to open the Steam client.", "system_control",
             {"action": "start_program", "target": "steam"},
             "Started steam (PID 3333)", "Steam is now open."),
            # kill_process
            ("Close Notepad", "The user wants to kill the Notepad process.", "system_control",
             {"action": "kill_process", "target": "notepad"},
             "Killed notepad", "Notepad has been closed."),
            ("Kill Chrome", "The user wants to terminate Chrome.", "system_control",
             {"action": "kill_process", "target": "chrome"},
             "Killed chrome", "Chrome has been closed."),
            ("Stop that process", "The user wants to kill a running process.", "system_control",
             {"action": "kill_process", "target": "process"},
             "Killed process", "The process has been terminated."),
            ("Close Discord", "The user wants to close Discord.", "system_control",
             {"action": "kill_process", "target": "discord"},
             "Killed discord", "Discord has been closed."),
            ("Force quit Spotify", "The user wants to forcefully close Spotify.", "system_control",
             {"action": "kill_process", "target": "spotify"},
             "Killed spotify", "Spotify has been force-closed."),
            # services
            ("Restart the print spooler", "The user wants to restart the Print Spooler service.", "system_control",
             {"action": "restart_service", "target": "Spooler"},
             "Restarted service Spooler", "The Print Spooler service has been restarted."),
            ("Stop the Bluetooth service", "The user wants to stop the Bluetooth service.", "system_control",
             {"action": "stop_service", "target": "bthserv"},
             "Stopped service bthserv", "The Bluetooth service has been stopped."),
            ("Start Windows Update service", "The user wants to start Windows Update.", "system_control",
             {"action": "start_service", "target": "wuauserv"},
             "Started service wuauserv", "Windows Update service is now running."),
            ("Restart the DNS client", "The user wants to restart DNS Client service.", "system_control",
             {"action": "restart_service", "target": "Dnscache"},
             "Restarted service Dnscache", "The DNS Client service has been restarted."),
            ("Stop the Windows Search service", "The user wants to stop Windows Search.", "system_control",
             {"action": "stop_service", "target": "WSearch"},
             "Stopped service WSearch", "Windows Search service has been stopped."),
        ]
        return [self._make_example(*args) for args in items]

    def _tool_shell(self) -> List[dict]:
        items = [
            ("List files on my desktop", "The user wants to see files on their desktop.", "shell",
             {"command": "Get-ChildItem -Path $env:USERPROFILE\\Desktop"},
             "file1.txt\nfile2.docx\nphoto.png", "Here are the files on your desktop:\n- file1.txt\n- file2.docx\n- photo.png"),
            ("What's my IP address?", "The user wants their IP address.", "shell",
             {"command": "ipconfig | Select-String 'IPv4'"},
             "IPv4 Address. . . . . . . . . . . : 192.168.1.100", "Your IPv4 address is 192.168.1.100."),
            ("Check disk space", "The user wants to see available disk space.", "shell",
             {"command": "Get-PSDrive -PSProvider FileSystem | Select-Object Name, @{N='Used(GB)';E={[math]::Round($_.Used/1GB,2)}}, @{N='Free(GB)';E={[math]::Round($_.Free/1GB,2)}}"},
             "Name Used(GB) Free(GB)\nC    234.5    265.5", "Your C: drive has 265.5 GB free out of 500 GB total."),
            ("Show running processes", "The user wants to see running processes.", "shell",
             {"command": "Get-Process | Sort-Object CPU -Descending | Select-Object -First 10 Name, CPU, WorkingSet"},
             "chrome   1234  500MB\ncode     800   300MB", "Top processes by CPU usage:\n1. chrome - CPU: 1234, Memory: 500MB\n2. code - CPU: 800, Memory: 300MB"),
            ("What version of Python is installed?", "The user wants to check Python version.", "shell",
             {"command": "python --version"},
             "Python 3.11.5", "You have Python 3.11.5 installed."),
            ("Show my network connections", "The user wants to see network connections.", "shell",
             {"command": "Get-NetTCPConnection | Where-Object State -eq 'Established' | Select-Object -First 10 LocalAddress, LocalPort, RemoteAddress, RemotePort"},
             "LocalAddress  LocalPort  RemoteAddress  RemotePort\n192.168.1.100 54321      142.250.80.46  443", "Here are your active network connections. You have an established connection to 142.250.80.46:443 from local port 54321."),
            ("How long has the system been running?", "The user wants system uptime.", "shell",
             {"command": "(Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime | Select-Object Days, Hours, Minutes"},
             "Days: 3, Hours: 14, Minutes: 22", "Your system has been running for 3 days, 14 hours, and 22 minutes."),
            ("Check if port 8080 is in use", "The user wants to check if port 8080 is being used.", "shell",
             {"command": "Get-NetTCPConnection -LocalPort 8080 -ErrorAction SilentlyContinue"},
             "No results", "Port 8080 is not currently in use."),
            ("Show environment variables", "The user wants to see environment variables.", "shell",
             {"command": "Get-ChildItem Env: | Select-Object -First 15 Name, Value"},
             "PATH=C:\\Windows\\system32;...\nUSERNAME=treyd", "Here are your environment variables. Your username is 'treyd'."),
            ("Create a new folder called Projects on my desktop", "The user wants to create a directory.", "shell",
             {"command": "New-Item -ItemType Directory -Path $env:USERPROFILE\\Desktop\\Projects -Force"},
             "Directory: C:\\Users\\treyd\\Desktop\\Projects", "Created the 'Projects' folder on your desktop."),
            ("What's my computer name?", "The user wants the hostname.", "shell",
             {"command": "hostname"},
             "DESKTOP-TREYD", "Your computer name is DESKTOP-TREYD."),
            ("Show installed programs", "The user wants to see installed software.", "shell",
             {"command": "Get-ItemProperty HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\* | Select-Object DisplayName, DisplayVersion | Sort-Object DisplayName | Select-Object -First 20"},
             "DisplayName          DisplayVersion\nGoogle Chrome        120.0.6099\nVS Code              1.85.0", "Here are some installed programs:\n- Google Chrome 120.0.6099\n- VS Code 1.85.0"),
            ("Ping google.com", "The user wants to ping Google.", "shell",
             {"command": "Test-Connection google.com -Count 4"},
             "Pinging google.com [142.250.80.46] with 32 bytes of data:\nReply from 142.250.80.46: time=15ms", "Ping to google.com successful. Average response time is 15ms."),
            ("Show my WiFi networks", "The user wants to see available WiFi.", "shell",
             {"command": "netsh wlan show networks"},
             "SSID 1 : MyNetwork\nNetwork type : Infrastructure\nSignal : 95%", "Available WiFi networks:\n- MyNetwork (Signal: 95%)"),
            ("What GPU do I have?", "The user wants GPU information.", "shell",
             {"command": "Get-CimInstance Win32_VideoController | Select-Object Name, DriverVersion, AdapterRAM"},
             "Name: AMD Radeon RX 7600\nDriverVersion: 31.0.24002.92\nAdapterRAM: 8589934592", "You have an AMD Radeon RX 7600 with 8GB VRAM, driver version 31.0.24002.92."),
            ("Show CPU info", "The user wants CPU details.", "shell",
             {"command": "Get-CimInstance Win32_Processor | Select-Object Name, NumberOfCores, MaxClockSpeed"},
             "Name: AMD Ryzen 7 5800X\nNumberOfCores: 8\nMaxClockSpeed: 3800", "You have an AMD Ryzen 7 5800X with 8 cores, max clock speed 3.8 GHz."),
            ("How much RAM do I have?", "The user wants RAM info.", "shell",
             {"command": "[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 2)"},
             "31.93", "You have approximately 32 GB of RAM."),
            ("Kill the process using port 3000", "The user wants to free up port 3000.", "shell",
             {"command": "Get-NetTCPConnection -LocalPort 3000 -ErrorAction SilentlyContinue | Select-Object OwningProcess | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }"},
             "Process stopped.", "Done. The process using port 3000 has been terminated."),
            ("Show disk partitions", "The user wants partition information.", "shell",
             {"command": "Get-Partition | Select-Object DiskNumber, PartitionNumber, Size, Type"},
             "DiskNumber PartitionNumber Size        Type\n0          1               100MB       System\n0          2               500GB       Basic", "Your disk has 2 partitions: a 100MB system partition and a 500GB basic partition."),
            ("Flush DNS cache", "The user wants to flush the DNS cache.", "shell",
             {"command": "ipconfig /flushdns"},
             "Successfully flushed the DNS Resolver Cache.", "DNS cache has been flushed successfully."),
        ]
        return [self._make_example(*args) for args in items]

    def _tool_web_search(self) -> List[dict]:
        items = [
            ("Search for Python tutorials", "The user wants to search the web for Python tutorials.", "web_search",
             {"query": "Python tutorials for beginners", "max_results": 5},
             "1. Python.org Tutorial - https://docs.python.org/3/tutorial/\n2. W3Schools Python - https://w3schools.com/python/", "Here are some Python tutorials:\n1. Python.org Tutorial - the official Python documentation tutorial\n2. W3Schools Python - interactive Python learning"),
            ("Find a recipe for pasta carbonara", "The user wants a pasta recipe.", "web_search",
             {"query": "pasta carbonara recipe", "max_results": 5},
             "1. Classic Carbonara - AllRecipes\n2. Authentic Italian Carbonara - Food Network", "I found some carbonara recipes:\n1. Classic Carbonara from AllRecipes\n2. Authentic Italian Carbonara from Food Network"),
            ("What's the weather in New York?", "The user wants weather information.", "web_search",
             {"query": "weather in New York today", "max_results": 3},
             "New York, NY: 45F, Partly Cloudy, Humidity 60%", "The weather in New York is currently 45F and partly cloudy with 60% humidity."),
            ("Search for the latest news about AI", "The user wants AI news.", "web_search",
             {"query": "latest AI news 2025", "max_results": 5},
             "1. OpenAI releases new model\n2. Meta open-sources Llama 4", "Here are the latest AI news:\n1. OpenAI releases new model\n2. Meta open-sources Llama 4"),
            ("Find free stock photo websites", "The user wants stock photo sites.", "web_search",
             {"query": "free stock photo websites", "max_results": 5},
             "1. Unsplash - https://unsplash.com\n2. Pexels - https://pexels.com\n3. Pixabay - https://pixabay.com", "Here are free stock photo websites:\n1. Unsplash\n2. Pexels\n3. Pixabay"),
            ("Look up the population of Japan", "The user wants Japan's population.", "web_search",
             {"query": "population of Japan 2025", "max_results": 3},
             "Japan population: approximately 123 million (2025)", "Japan's population is approximately 123 million as of 2025."),
            ("Search for how to fix a blue screen error", "The user needs help with BSOD.", "web_search",
             {"query": "how to fix blue screen of death Windows 11", "max_results": 5},
             "1. Microsoft Support: Troubleshoot BSOD\n2. Run SFC /scannow\n3. Update drivers", "To fix a Blue Screen error on Windows 11:\n1. Run SFC /scannow in an elevated command prompt\n2. Update your drivers\n3. Check Microsoft Support for specific error codes"),
            ("Find Python libraries for web scraping", "The user wants web scraping tools.", "web_search",
             {"query": "best Python web scraping libraries", "max_results": 5},
             "1. BeautifulSoup\n2. Scrapy\n3. Selenium\n4. Requests-HTML", "Popular Python web scraping libraries:\n1. BeautifulSoup - simple HTML parsing\n2. Scrapy - full framework for crawling\n3. Selenium - browser automation\n4. Requests-HTML - modern HTTP with rendering"),
            ("Search for gaming headset reviews", "The user wants headset recommendations.", "web_search",
             {"query": "best gaming headset 2025 reviews", "max_results": 5},
             "1. HyperX Cloud III - 9/10\n2. SteelSeries Arctis Nova 7 - 8.5/10", "Top gaming headsets:\n1. HyperX Cloud III - rated 9/10\n2. SteelSeries Arctis Nova 7 - rated 8.5/10"),
            ("Find the current Bitcoin price", "The user wants cryptocurrency price.", "web_search",
             {"query": "Bitcoin price today USD", "max_results": 3},
             "Bitcoin (BTC): $67,432.15 USD (+2.3%)", "Bitcoin is currently trading at $67,432.15 USD, up 2.3% today."),
            ("Search for how to learn machine learning", "The user wants ML learning resources.", "web_search",
             {"query": "how to learn machine learning beginner guide", "max_results": 5},
             "1. Andrew Ng's Coursera ML course\n2. fast.ai\n3. Kaggle Learn", "Here are great resources to learn machine learning:\n1. Andrew Ng's Machine Learning course on Coursera\n2. fast.ai - practical deep learning\n3. Kaggle Learn - hands-on tutorials"),
            ("Look up Windows 11 system requirements", "The user wants Win11 requirements.", "web_search",
             {"query": "Windows 11 minimum system requirements", "max_results": 3},
             "CPU: 1 GHz, 2+ cores, 64-bit\nRAM: 4 GB\nStorage: 64 GB\nTPM: 2.0", "Windows 11 minimum requirements:\n- CPU: 1 GHz with 2+ cores (64-bit)\n- RAM: 4 GB\n- Storage: 64 GB\n- TPM: Version 2.0"),
            ("Search for remote job listings", "The user wants remote work opportunities.", "web_search",
             {"query": "remote job listings software developer", "max_results": 5},
             "1. LinkedIn Remote Jobs\n2. We Work Remotely\n3. Remote.co", "Here are places to find remote developer jobs:\n1. LinkedIn Remote Jobs\n2. We Work Remotely\n3. Remote.co"),
            ("Find the best pizza places near me", "The user wants local pizza places.", "web_search",
             {"query": "best pizza restaurants near me", "max_results": 5},
             "1. Joe's Pizza - 4.8 stars\n2. Domino's - 4.2 stars\n3. Papa John's - 4.0 stars", "Top pizza places nearby:\n1. Joe's Pizza - 4.8 stars\n2. Domino's - 4.2 stars\n3. Papa John's - 4.0 stars"),
            ("Search for Rust programming language tutorial", "The user wants Rust tutorials.", "web_search",
             {"query": "Rust programming language beginner tutorial", "max_results": 5},
             "1. The Rust Book - doc.rust-lang.org/book\n2. Rust by Example\n3. Rustlings exercises", "Rust learning resources:\n1. The Rust Book (official)\n2. Rust by Example\n3. Rustlings exercises"),
        ]
        return [self._make_example(*args) for args in items]

    def _tool_web_fetch(self) -> List[dict]:
        items = [
            ("Read this article: https://example.com/article", "The user wants to fetch webpage content.", "web_fetch",
             {"url": "https://example.com/article"},
             "Article Title: How to Code\nContent: This is a guide to coding...", "Here's the article content:\n\nTitle: How to Code\nThis is a guide to coding..."),
            ("Get the content of https://news.ycombinator.com", "The user wants to read Hacker News.", "web_fetch",
             {"url": "https://news.ycombinator.com"},
             "Hacker News\n1. Show HN: My new project\n2. AI advances in 2025", "Here's what's on Hacker News:\n1. Show HN: My new project\n2. AI advances in 2025"),
            ("Fetch https://api.github.com/repos/python/cpython", "The user wants to fetch a GitHub API endpoint.", "web_fetch",
             {"url": "https://api.github.com/repos/python/cpython"},
             '{"name": "cpython", "stars": 58000, "language": "Python"}', "The CPython repository has 58,000 stars and is written in Python."),
            ("What does this page say? https://docs.python.org/3/tutorial/", "The user wants page content.", "web_fetch",
             {"url": "https://docs.python.org/3/tutorial/"},
             "The Python Tutorial. Python is an easy to learn, powerful programming language.", "The Python Tutorial page says: Python is an easy to learn, powerful programming language."),
            ("Read https://en.wikipedia.org/wiki/Artificial_intelligence", "The user wants to read a Wikipedia article.", "web_fetch",
             {"url": "https://en.wikipedia.org/wiki/Artificial_intelligence"},
             "Artificial intelligence (AI) is the intelligence of machines...", "From Wikipedia: Artificial intelligence (AI) is the intelligence of machines..."),
            ("Fetch the README from https://raw.githubusercontent.com/user/repo/main/README.md", "The user wants a raw file from GitHub.", "web_fetch",
             {"url": "https://raw.githubusercontent.com/user/repo/main/README.md"},
             "# My Project\nA great tool for...", "Here's the README:\n# My Project\nA great tool for..."),
            ("Download the JSON from https://jsonplaceholder.typicode.com/posts/1", "The user wants JSON data.", "web_fetch",
             {"url": "https://jsonplaceholder.typicode.com/posts/1"},
             '{"userId": 1, "id": 1, "title": "test post", "body": "content here"}', "Here's the JSON data:\n- userId: 1\n- title: test post\n- body: content here"),
            ("Check if this website is up: https://google.com", "The user wants to check website availability.", "web_fetch",
             {"url": "https://google.com"},
             "Google. Search the world's information.", "Yes, google.com is up and responding normally."),
            ("Scrape this page for me: https://example.com/products", "The user wants page content.", "web_fetch",
             {"url": "https://example.com/products"},
             "Product 1: Widget - $9.99\nProduct 2: Gadget - $19.99", "Here are the products listed:\n1. Widget - $9.99\n2. Gadget - $19.99"),
            ("What's on https://reddit.com/r/programming", "The user wants subreddit content.", "web_fetch",
             {"url": "https://reddit.com/r/programming"},
             "r/programming - Top posts:\n1. New language features\n2. Best practices guide", "Top posts on r/programming:\n1. New language features\n2. Best practices guide"),
        ]
        return [self._make_example(*args) for args in items]

    def _tool_file_read(self) -> List[dict]:
        items = [
            ("Read my notes.txt", "The user wants to read a file called notes.txt.", "file_read",
             {"path": "notes.txt"},
             "Meeting notes from Monday:\n- Discuss project timeline\n- Review budget", "Here are the contents of notes.txt:\n\nMeeting notes from Monday:\n- Discuss project timeline\n- Review budget"),
            ("Show me the config file", "The user wants to see a configuration file.", "file_read",
             {"path": "config.json"},
             '{"debug": true, "port": 8080, "database": "sqlite"}', "Here's the config file:\n- debug: enabled\n- port: 8080\n- database: sqlite"),
            ("What's in the README?", "The user wants to read the README file.", "file_read",
             {"path": "README.md"},
             "# Project Name\nA description of the project.", "The README says:\n# Project Name\nA description of the project."),
            ("Open my todo list", "The user wants to read their todo file.", "file_read",
             {"path": "todo.txt"},
             "1. Buy groceries\n2. Finish report\n3. Call dentist", "Your todo list:\n1. Buy groceries\n2. Finish report\n3. Call dentist"),
            ("Read C:\\Users\\treyd\\Documents\\report.docx", "The user wants to read a specific file.", "file_read",
             {"path": "C:\\Users\\treyd\\Documents\\report.docx"},
             "Quarterly Report Q4 2024\nRevenue: $1.2M", "Here's the report content:\nQuarterly Report Q4 2024\nRevenue: $1.2M"),
            ("Show me the .env file", "The user wants to see environment configuration.", "file_read",
             {"path": ".env"},
             "DATABASE_URL=sqlite:///db.sqlite3\nSECRET_KEY=abc123", "Here's your .env file:\nDATABASE_URL=sqlite:///db.sqlite3\nSECRET_KEY=abc123"),
            ("Read the log file", "The user wants to check logs.", "file_read",
             {"path": "app.log"},
             "[INFO] Server started on port 8000\n[ERROR] Connection timeout", "Log contents:\n[INFO] Server started on port 8000\n[ERROR] Connection timeout"),
            ("What's in package.json?", "The user wants to see Node.js project config.", "file_read",
             {"path": "package.json"},
             '{"name": "my-app", "version": "1.0.0", "dependencies": {"react": "^18.0.0"}}', "package.json contents:\n- name: my-app\n- version: 1.0.0\n- dependencies: react ^18.0.0"),
            ("Read requirements.txt", "The user wants Python dependencies.", "file_read",
             {"path": "requirements.txt"},
             "flask==3.0.0\nrequests==2.31.0\nnumpy==1.26.0", "Python dependencies:\n- flask 3.0.0\n- requests 2.31.0\n- numpy 1.26.0"),
            ("Show me the SSH config", "The user wants SSH configuration.", "file_read",
             {"path": "C:\\Users\\treyd\\.ssh\\config"},
             "Host github.com\n  IdentityFile ~/.ssh/id_ed25519\n  User git", "Your SSH config:\nHost: github.com\nIdentityFile: ~/.ssh/id_ed25519\nUser: git"),
        ]
        return [self._make_example(*args) for args in items]

    def _tool_file_write(self) -> List[dict]:
        items = [
            ("Create a file called todo.txt with my tasks", "The user wants to create a new file.", "file_write",
             {"path": "todo.txt", "content": "1. Buy groceries\n2. Finish report\n3. Call dentist", "mode": "write"},
             "Written 56 bytes to todo.txt", "I've created todo.txt with your tasks."),
            ("Save this to notes.md: Meeting notes from today", "The user wants to save notes.", "file_write",
             {"path": "notes.md", "content": "# Meeting Notes\n\nMeeting notes from today.", "mode": "write"},
             "Written 42 bytes to notes.md", "Saved your meeting notes to notes.md."),
            ("Append 'Buy milk' to my shopping list", "The user wants to add to an existing file.", "file_write",
             {"path": "shopping.txt", "content": "\nBuy milk", "mode": "append"},
             "Appended 9 bytes to shopping.txt", "Added 'Buy milk' to your shopping list."),
            ("Create a Python script that prints hello world", "The user wants a Python file.", "file_write",
             {"path": "hello.py", "content": "print('Hello, World!')", "mode": "write"},
             "Written 22 bytes to hello.py", "Created hello.py with a hello world script."),
            ("Write a JSON config file", "The user wants a JSON config.", "file_write",
             {"path": "config.json", "content": "{\n  \"debug\": true,\n  \"port\": 8080\n}", "mode": "write"},
             "Written 35 bytes to config.json", "Created config.json with your settings."),
            ("Create an HTML file with a basic template", "The user wants an HTML file.", "file_write",
             {"path": "index.html", "content": "<!DOCTYPE html>\n<html>\n<head><title>My Page</title></head>\n<body><h1>Hello</h1></body>\n</html>", "mode": "write"},
             "Written 95 bytes to index.html", "Created index.html with a basic HTML template."),
            ("Save my essay to essay.txt", "The user wants to save text.", "file_write",
             {"path": "essay.txt", "content": "The Impact of Technology\n\nTechnology has transformed our lives in countless ways.", "mode": "write"},
             "Written 80 bytes to essay.txt", "Saved your essay to essay.txt."),
            ("Create a .gitignore file", "The user wants a gitignore file.", "file_write",
             {"path": ".gitignore", "content": "node_modules/\n__pycache__/\n*.pyc\n.env\n.vscode/\ndist/", "mode": "write"},
             "Written 55 bytes to .gitignore", "Created .gitignore with common exclusions."),
            ("Add a new line to the log file", "The user wants to append to a log.", "file_write",
             {"path": "app.log", "content": "\n[2025-01-15] User logged in", "mode": "append"},
             "Appended 29 bytes to app.log", "Added the log entry to app.log."),
            ("Create a CSV file with headers", "The user wants a CSV file.", "file_write",
             {"path": "data.csv", "content": "name,age,city\nAlice,30,NYC\nBob,25,LA", "mode": "write"},
             "Written 38 bytes to data.csv", "Created data.csv with headers and sample data."),
        ]
        return [self._make_example(*args) for args in items]

    def _tool_file_delete(self) -> List[dict]:
        items = [
            ("Delete that file", "The user wants to delete a file.", "file_delete",
             {"path": "temp.txt"},
             "Deleted temp.txt", "temp.txt has been deleted."),
            ("Remove the temp folder", "The user wants to remove a directory.", "file_delete",
             {"path": "temp/", "recursive": True},
             "Deleted temp/ and all contents", "The temp folder and all its contents have been removed."),
            ("Delete old_backup.zip", "The user wants to remove a backup file.", "file_delete",
             {"path": "old_backup.zip"},
             "Deleted old_backup.zip", "old_backup.zip has been deleted."),
            ("Clean up the build directory", "The user wants to remove build artifacts.", "file_delete",
             {"path": "build/", "recursive": True},
             "Deleted build/ and all contents", "The build directory has been cleaned up."),
            ("Remove the log file", "The user wants to delete a log.", "file_delete",
             {"path": "app.log"},
             "Deleted app.log", "The log file has been deleted."),
            ("Delete all files in the cache folder", "The user wants to clear cache.", "file_delete",
             {"path": "cache/", "recursive": True},
             "Deleted cache/ and all contents", "Cache folder has been cleared."),
            ("Remove test_output.json", "The user wants to delete test output.", "file_delete",
             {"path": "test_output.json"},
             "Deleted test_output.json", "test_output.json has been removed."),
            ("Delete the downloads folder contents", "The user wants to clear downloads.", "file_delete",
             {"path": "downloads/", "recursive": True},
             "Deleted downloads/ and all contents", "Downloads folder has been cleared."),
            ("Remove debug.log", "The user wants to delete a debug log.", "file_delete",
             {"path": "debug.log"},
             "Deleted debug.log", "debug.log has been deleted."),
            ("Clean up node_modules", "The user wants to remove node_modules.", "file_delete",
             {"path": "node_modules/", "recursive": True},
             "Deleted node_modules/ and all contents", "node_modules has been removed."),
        ]
        return [self._make_example(*args) for args in items]

    def _tool_calculator(self) -> List[dict]:
        items = [
            ("What's 15% of 230?", "The user wants a percentage calculation.", "calculator",
             {"expression": "230 * 0.15"},
             "34.5", "15% of 230 is 34.50."),
            ("Calculate 127 times 43", "The user wants multiplication.", "calculator",
             {"expression": "127 * 43"},
             "5461", "127 times 43 equals 5,461."),
            ("What's the square root of 144?", "The user wants a square root.", "calculator",
             {"expression": "144 ** 0.5"},
             "12.0", "The square root of 144 is 12."),
            ("Calculate compound interest: $1000 at 5% for 10 years", "The user wants compound interest.", "calculator",
             {"expression": "1000 * (1 + 0.05) ** 10"},
             "1628.894626777442", "With $1,000 at 5% interest compounded annually for 10 years, you'd have $1,628.89."),
            ("Convert 100 Fahrenheit to Celsius", "The user wants temperature conversion.", "calculator",
             {"expression": "(100 - 32) * 5/9"},
             "37.77777777777778", "100F is approximately 37.78C."),
            ("What's 2 to the power of 16?", "The user wants an exponent calculation.", "calculator",
             {"expression": "2 ** 16"},
             "65536", "2^16 = 65,536."),
            ("Calculate 1234 divided by 56", "The user wants division.", "calculator",
             {"expression": "1234 / 56"},
             "22.035714285714285", "1,234 divided by 56 is approximately 22.04."),
            ("What's the area of a circle with radius 7?", "The user wants circle area.", "calculator",
             {"expression": "3.14159265358979 * 7 ** 2"},
             "153.93804002589985", "The area of a circle with radius 7 is approximately 153.94 square units."),
            ("How many seconds are in a year?", "The user wants time conversion.", "calculator",
             {"expression": "365 * 24 * 60 * 60"},
             "31536000", "There are 31,536,000 seconds in a year."),
            ("Calculate BMI: weight 180 lbs, height 5'10\"", "The user wants BMI calculation.", "calculator",
             {"expression": "(180 / (70 ** 2)) * 703"},
             "25.82", "Your BMI is approximately 25.82 (5'10\", 180 lbs)."),
            ("What's 20% tip on a $85 bill?", "The user wants tip calculation.", "calculator",
             {"expression": "85 * 0.20"},
             "17.0", "A 20% tip on $85 is $17.00, making the total $102.00."),
            ("Convert 5 miles to kilometers", "The user wants distance conversion.", "calculator",
             {"expression": "5 * 1.60934"},
             "8.0467", "5 miles is approximately 8.05 kilometers."),
        ]
        return [self._make_example(*args) for args in items]

    def _tool_code_execute(self) -> List[dict]:
        items = [
            ("Run this Python code: print(sum(range(100)))", "The user wants to execute Python code.", "code_execute",
             {"code": "print(sum(range(100)))"},
             "4950", "The sum of numbers from 0 to 99 is 4,950."),
            ("Calculate the first 10 Fibonacci numbers", "The user wants Fibonacci numbers.", "code_execute",
             {"code": "fib = [0, 1]\nfor i in range(8):\n    fib.append(fib[-1] + fib[-2])\nprint(fib)"},
             "[0, 1, 1, 2, 3, 5, 8, 13, 21, 34]", "The first 10 Fibonacci numbers are: 0, 1, 1, 2, 3, 5, 8, 13, 21, 34."),
            ("Generate a random password", "The user wants a random password.", "code_execute",
             {"code": "import secrets, string\nchars = string.ascii_letters + string.digits + '!@#$%'\npassword = ''.join(secrets.choice(chars) for _ in range(16))\nprint(password)"},
             "kX9#mP2$nQ7!wR4j", "Here's a random 16-character password: kX9#mP2$nQ7!wR4j"),
            ("Sort this list: [5, 2, 8, 1, 9, 3]", "The user wants a sorted list.", "code_execute",
             {"code": "nums = [5, 2, 8, 1, 9, 3]\nprint(sorted(nums))"},
             "[1, 2, 3, 5, 8, 9]", "The sorted list is: [1, 2, 3, 5, 8, 9]."),
            ("Check if 'racecar' is a palindrome", "The user wants a palindrome check.", "code_execute",
             {"code": "word = 'racecar'\nresult = word == word[::-1]\nprint(f'{word} is{\" \" if result else \" not \"}a palindrome')"},
             "racecar is a palindrome", "Yes, 'racecar' is a palindrome."),
            ("Count the words in this sentence: 'The quick brown fox jumps over the lazy dog'", "The user wants word count.", "code_execute",
             {"code": "sentence = 'The quick brown fox jumps over the lazy dog'\nprint(f'Word count: {len(sentence.split())}')"},
             "Word count: 9", "The sentence has 9 words."),
            ("Find all prime numbers under 50", "The user wants prime numbers.", "code_execute",
             {"code": "primes = [n for n in range(2, 50) if all(n % i != 0 for i in range(2, int(n**0.5)+1))]\nprint(primes)"},
             "[2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47]", "Prime numbers under 50: 2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47."),
            ("Convert this JSON to a formatted table", "The user wants JSON formatting.", "code_execute",
             {"code": "import json\ndata = [{'name': 'Alice', 'age': 30}, {'name': 'Bob', 'age': 25}]\nfor d in data:\n    print(f\"{d['name']:>10} | {d['age']}\")"},
             "     Alice | 30\n       Bob | 25", "Here's the formatted table:\n     Alice | 30\n       Bob | 25"),
            ("Calculate factorial of 20", "The user wants a factorial.", "code_execute",
             {"code": "import math\nprint(math.factorial(20))"},
             "2432902008176640000", "20! = 2,432,902,008,176,640,000."),
            ("Reverse a string: 'Hello World'", "The user wants string reversal.", "code_execute",
             {"code": "print('Hello World'[::-1])"},
             "dlroW olleH", "Reversed: 'dlroW olleH'."),
        ]
        return [self._make_example(*args) for args in items]

    def _tool_memory_search(self) -> List[dict]:
        items = [
            ("What did we talk about yesterday?", "The user wants to search past conversations.", "memory_search",
             {"query": "yesterday conversation", "collection": "conversations"},
             "Found 3 results: 1. Discussed project timeline 2. Talked about Python 3. Reviewed code", "Yesterday we discussed:\n1. Project timeline\n2. Python programming\n3. Code review"),
            ("Find our conversation about machine learning", "The user wants to recall an ML discussion.", "memory_search",
             {"query": "machine learning discussion"},
             "Found: Discussion about neural networks and training data from last week", "I found our machine learning conversation from last week where we discussed neural networks and training data."),
            ("Do you remember the file we worked on?", "The user wants to recall a previous file.", "memory_search",
             {"query": "file we worked on edited"},
             "Found: Edited config.py and main.py on Tuesday", "Yes, we worked on config.py and main.py on Tuesday."),
            ("What was that command you ran earlier?", "The user wants to recall a command.", "memory_search",
             {"query": "command executed shell"},
             "Found: Ran 'pip install flask' and 'python app.py'", "Earlier I ran:\n- pip install flask\n- python app.py"),
            ("Search for when we talked about Docker", "The user wants Docker conversation.", "memory_search",
             {"query": "Docker containers setup"},
             "Found: Docker setup discussion - configured nginx container", "We discussed Docker setup and configured an nginx container."),
            ("Recall the error we fixed last time", "The user wants to remember a bug fix.", "memory_search",
             {"query": "error fix bug resolved"},
             "Found: Fixed ImportError in utils.py by adding missing dependency", "Last time we fixed an ImportError in utils.py by adding a missing dependency."),
            ("What projects have we worked on?", "The user wants project history.", "memory_search",
             {"query": "projects worked on created"},
             "Found: 1. Web scraper project 2. Todo app 3. API server", "We've worked on:\n1. Web scraper project\n2. Todo app\n3. API server"),
            ("Find conversations about security", "The user wants security discussions.", "memory_search",
             {"query": "security authentication encryption"},
             "Found: Discussed API authentication and JWT tokens", "I found our security discussion about API authentication and JWT tokens."),
            ("What did I ask you to install?", "The user wants installation history.", "memory_search",
             {"query": "install package software"},
             "Found: Installed Python, VS Code, and Node.js", "You asked me to install:\n- Python\n- VS Code\n- Node.js"),
            ("Search for our database discussion", "The user wants database conversation.", "memory_search",
             {"query": "database SQL schema"},
             "Found: Designed user table schema with PostgreSQL", "We discussed database design and created a user table schema with PostgreSQL."),
        ]
        return [self._make_example(*args) for args in items]

    def _tool_system_map(self) -> List[dict]:
        items = [
            ("What software is installed on my computer?", "The user wants to see installed software.", "system_map",
             {"query_type": "software"},
             "Installed: Chrome, VS Code, Python 3.11, Node.js 20, Steam, Discord", "Here's your installed software:\n- Chrome, VS Code, Python 3.11, Node.js 20, Steam, Discord"),
            ("Show my hardware specs", "The user wants hardware information.", "system_map",
             {"query_type": "hardware"},
             "CPU: AMD Ryzen 7 5800X\nGPU: AMD Radeon RX 7600\nRAM: 32GB\nStorage: 1TB NVMe", "Your hardware specs:\n- CPU: AMD Ryzen 7 5800X\n- GPU: AMD Radeon RX 7600\n- RAM: 32GB\n- Storage: 1TB NVMe"),
            ("List running processes", "The user wants to see current processes.", "system_map",
             {"query_type": "processes"},
             "Top processes: chrome (15%), code (8%), steam (5%)", "Top running processes:\n1. Chrome - 15% CPU\n2. VS Code - 8% CPU\n3. Steam - 5% CPU"),
            ("Give me a system summary", "The user wants an overview.", "system_map",
             {"query_type": "summary"},
             "OS: Windows 11\nCPU: 8 cores, 25% usage\nRAM: 16/32 GB used\nDisk: 500/1000 GB used", "System summary:\n- OS: Windows 11\n- CPU: 8 cores at 25% usage\n- RAM: 16/32 GB used\n- Disk: 500/1000 GB used"),
            ("What network adapters do I have?", "The user wants network information.", "system_map",
             {"query_type": "network"},
             "Ethernet: Intel I225-V (Connected)\nWiFi: Intel AX211 (Connected)", "Your network adapters:\n- Ethernet: Intel I225-V (Connected)\n- WiFi: Intel AX211 (Connected)"),
            ("Show my display configuration", "The user wants display info.", "system_map",
             {"query_type": "displays"},
             "Monitor 1: Dell 27\" 2560x1440 144Hz\nMonitor 2: LG 24\" 1920x1080 60Hz", "Your displays:\n1. Dell 27\" - 2560x1440 @ 144Hz\n2. LG 24\" - 1920x1080 @ 60Hz"),
            ("What USB devices are connected?", "The user wants USB device info.", "system_map",
             {"query_type": "usb"},
             "USB: Keyboard, Mouse, External HDD, Webcam", "Connected USB devices:\n- Keyboard\n- Mouse\n- External HDD\n- Webcam"),
            ("Check system health", "The user wants health status.", "system_map",
             {"query_type": "summary"},
             "CPU: 25% (OK)\nRAM: 50% (OK)\nDisk: 50% (OK)\nTemp: 55C (OK)", "System health check:\n- CPU: 25% - OK\n- RAM: 50% - OK\n- Disk: 50% - OK\n- Temperature: 55C - OK"),
            ("What audio devices do I have?", "The user wants audio device info.", "system_map",
             {"query_type": "audio"},
             "Output: Speakers (Realtek), Headphones (HyperX)\nInput: Microphone (Blue Yeti)", "Your audio devices:\nOutput: Speakers (Realtek), Headphones (HyperX)\nInput: Microphone (Blue Yeti)"),
            ("Show storage drives", "The user wants disk information.", "system_map",
             {"query_type": "storage"},
             "C: 1TB NVMe (500GB free)\nD: 2TB HDD (1.5TB free)", "Your storage:\n- C: 1TB NVMe (500GB free)\n- D: 2TB HDD (1.5TB free)"),
        ]
        return [self._make_example(*args) for args in items]

    def _tool_audio_control(self) -> List[dict]:
        items = [
            ("Set volume to 50%", "The user wants to adjust the volume.", "audio_control",
             {"action": "set_volume", "value": 50},
             "Volume set to 50%", "Volume has been set to 50%."),
            ("Mute the sound", "The user wants to mute audio.", "audio_control",
             {"action": "mute"},
             "Audio muted", "Sound has been muted."),
            ("Unmute the sound", "The user wants to unmute.", "audio_control",
             {"action": "unmute"},
             "Audio unmuted", "Sound has been unmuted."),
            ("Turn the volume up", "The user wants to increase volume.", "audio_control",
             {"action": "set_volume", "value": 75},
             "Volume set to 75%", "Volume increased to 75%."),
            ("Turn the volume down to 25", "The user wants to decrease volume.", "audio_control",
             {"action": "set_volume", "value": 25},
             "Volume set to 25%", "Volume decreased to 25%."),
            ("Say hello to me", "The user wants text-to-speech.", "audio_control",
             {"action": "speak", "value": "Hello! How can I help you today?"},
             "Speaking: Hello! How can I help you today?", "I said: Hello! How can I help you today?"),
            ("Read this text aloud: The weather is nice today", "The user wants TTS.", "audio_control",
             {"action": "speak", "value": "The weather is nice today"},
             "Speaking: The weather is nice today", "I've read the text aloud."),
            ("Set volume to maximum", "The user wants max volume.", "audio_control",
             {"action": "set_volume", "value": 100},
             "Volume set to 100%", "Volume is now at maximum (100%)."),
            ("What's the current volume level?", "The user wants to check volume.", "audio_control",
             {"action": "get_volume"},
             "Current volume: 50%", "The current volume is at 50%."),
            ("Set volume to 30 percent", "The user wants specific volume.", "audio_control",
             {"action": "set_volume", "value": 30},
             "Volume set to 30%", "Volume set to 30%."),
        ]
        return [self._make_example(*args) for args in items]

    def _tool_software_control(self) -> List[dict]:
        items = [
            ("Install Firefox", "The user wants to install Firefox browser.", "software_control",
             {"action": "install", "package": "firefox"},
             "Installing Firefox... Done.", "Firefox has been installed successfully."),
            ("Update all packages", "The user wants to update all installed software.", "software_control",
             {"action": "update_all"},
             "Updated 5 packages: chrome, vscode, python, node, git", "Updated 5 packages: Chrome, VS Code, Python, Node.js, and Git."),
            ("Search for VS Code", "The user wants to find a package.", "software_control",
             {"action": "search", "package": "vscode"},
             "Found: Visual Studio Code (vscode) - Version 1.85.0", "Found Visual Studio Code (vscode) version 1.85.0."),
            ("Uninstall Steam", "The user wants to remove Steam.", "software_control",
             {"action": "uninstall", "package": "steam"},
             "Uninstalled Steam", "Steam has been uninstalled."),
            ("Install Node.js", "The user wants to install Node.", "software_control",
             {"action": "install", "package": "nodejs"},
             "Installing Node.js... Done. Version 20.10.0", "Node.js 20.10.0 has been installed."),
            ("Install Git", "The user wants to install Git.", "software_control",
             {"action": "install", "package": "git"},
             "Installing Git... Done. Version 2.43.0", "Git 2.43.0 has been installed."),
            ("Check for updates", "The user wants to check available updates.", "software_control",
             {"action": "check_updates"},
             "3 updates available: chrome, python, vscode", "3 updates available:\n- Chrome\n- Python\n- VS Code"),
            ("Install VLC media player", "The user wants VLC.", "software_control",
             {"action": "install", "package": "vlc"},
             "Installing VLC... Done.", "VLC media player has been installed."),
            ("Install 7-Zip", "The user wants an archive tool.", "software_control",
             {"action": "install", "package": "7zip"},
             "Installing 7-Zip... Done.", "7-Zip has been installed."),
            ("Search for a PDF reader", "The user wants PDF software.", "software_control",
             {"action": "search", "package": "pdf reader"},
             "Found: Adobe Acrobat Reader, Sumatra PDF, Foxit Reader", "PDF readers available:\n- Adobe Acrobat Reader\n- Sumatra PDF\n- Foxit Reader"),
        ]
        return [self._make_example(*args) for args in items]

    def _tool_screen_capture(self) -> List[dict]:
        items = [
            ("Take a screenshot", "The user wants a screenshot of the full screen.", "screen_capture",
             {"region": "full"},
             "Screenshot saved to screenshot_001.png (1920x1080)", "Screenshot taken and saved to screenshot_001.png."),
            ("Capture the screen", "The user wants to capture the display.", "screen_capture",
             {"region": "full"},
             "Screenshot saved to screenshot_002.png (2560x1440)", "Screen captured and saved to screenshot_002.png."),
            ("Take a screenshot of the active window", "The user wants a window screenshot.", "screen_capture",
             {"region": "active_window"},
             "Screenshot of 'Visual Studio Code' saved to screenshot_003.png", "Captured the active window (Visual Studio Code)."),
            ("Screenshot the top half of the screen", "The user wants a partial screenshot.", "screen_capture",
             {"region": "0,0,1920,540"},
             "Screenshot saved to screenshot_004.png (1920x540)", "Captured the top half of the screen."),
            ("Capture my desktop", "The user wants a desktop screenshot.", "screen_capture",
             {"region": "full"},
             "Screenshot saved to screenshot_005.png (1920x1080)", "Desktop screenshot saved."),
            ("Take a screenshot and show me what's on screen", "The user wants to see the screen.", "screen_capture",
             {"region": "full"},
             "Screenshot saved to screenshot_006.png", "Here's what's currently on your screen. [screenshot_006.png]"),
            ("Screenshot the left monitor", "The user wants a specific monitor screenshot.", "screen_capture",
             {"region": "monitor_1"},
             "Screenshot of monitor 1 saved", "Captured the left monitor."),
            ("Grab a screenshot for me", "The user wants a quick screenshot.", "screen_capture",
             {"region": "full"},
             "Screenshot saved to screenshot_007.png", "Screenshot taken and saved."),
            ("Capture what's on my screen right now", "The user wants current screen state.", "screen_capture",
             {"region": "full"},
             "Screenshot saved to screenshot_008.png (1920x1080)", "Captured current screen state."),
            ("Take a picture of this window", "The user wants active window capture.", "screen_capture",
             {"region": "active_window"},
             "Screenshot of active window saved", "Captured the current window."),
        ]
        return [self._make_example(*args) for args in items]

    def _tool_container_control(self) -> List[dict]:
        items = [
            ("List Docker containers", "The user wants to see Docker containers.", "container_control",
             {"action": "list"},
             "CONTAINER ID  IMAGE   STATUS\nabc123  nginx   Up 2 hours\ndef456  redis   Up 1 hour", "Running Docker containers:\n1. nginx (abc123) - Up 2 hours\n2. redis (def456) - Up 1 hour"),
            ("Start the nginx container", "The user wants to start a container.", "container_control",
             {"action": "start", "target": "nginx"},
             "Started container nginx (abc123)", "The nginx container is now running."),
            ("Stop the Redis container", "The user wants to stop a container.", "container_control",
             {"action": "stop", "target": "redis"},
             "Stopped container redis (def456)", "The Redis container has been stopped."),
            ("Show Docker container logs for nginx", "The user wants container logs.", "container_control",
             {"action": "logs", "target": "nginx"},
             "2025-01-15 10:00:00 [notice] nginx/1.25.3\n2025-01-15 10:00:01 [notice] start worker processes", "Nginx container logs:\n- Started nginx/1.25.3\n- Worker processes running"),
            ("Run a new Ubuntu container", "The user wants to create a container.", "container_control",
             {"action": "run", "target": "ubuntu:latest", "command": "/bin/bash"},
             "Created container ubuntu_1 (ghi789)", "Created and started a new Ubuntu container (ghi789)."),
            ("Remove the stopped containers", "The user wants to clean up containers.", "container_control",
             {"action": "prune"},
             "Removed 3 stopped containers, freed 500MB", "Cleaned up 3 stopped containers, freed 500MB of space."),
            ("Show Docker images", "The user wants to see available images.", "container_control",
             {"action": "images"},
             "REPOSITORY  TAG     SIZE\nnginx       latest  187MB\nredis       latest  130MB\nubuntu      latest  77MB", "Docker images:\n- nginx:latest (187MB)\n- redis:latest (130MB)\n- ubuntu:latest (77MB)"),
            ("Restart the database container", "The user wants to restart a container.", "container_control",
             {"action": "restart", "target": "postgres"},
             "Restarted container postgres", "The PostgreSQL container has been restarted."),
            ("List WSL distributions", "The user wants WSL info.", "container_control",
             {"action": "wsl_list"},
             "Ubuntu-22.04 (Default)\nDebian", "WSL distributions:\n1. Ubuntu-22.04 (Default)\n2. Debian"),
            ("Check container resource usage", "The user wants container stats.", "container_control",
             {"action": "stats"},
             "nginx: CPU 2.5%, MEM 50MB\nredis: CPU 0.5%, MEM 30MB", "Container resource usage:\n- nginx: 2.5% CPU, 50MB RAM\n- redis: 0.5% CPU, 30MB RAM"),
        ]
        return [self._make_example(*args) for args in items]

    # ------------------------------------------------------------------
    # B. Program launching examples (~100 total)
    # ------------------------------------------------------------------

    def _generate_program_launch_examples(self) -> List[dict]:
        """Generate varied natural-language program launch examples."""
        programs = [
            # (exe/target, [natural phrasings...])
            ("chrome", ["open Chrome", "launch Google Chrome", "start the browser", "open a web browser", "open Chrome browser"]),
            ("msedge", ["open Edge", "launch Microsoft Edge", "start Edge browser", "open the Edge browser"]),
            ("firefox", ["open Firefox", "launch Mozilla Firefox", "start Firefox browser"]),
            ("brave", ["open Brave", "launch Brave browser", "start Brave"]),
            ("notepad", ["open Notepad", "launch Notepad", "start a text editor", "open the text editor"]),
            ("wordpad", ["open WordPad", "launch WordPad", "start WordPad"]),
            ("calc", ["open the calculator", "launch calculator", "start the Windows calculator", "I need a calculator"]),
            ("mspaint", ["open Paint", "launch Microsoft Paint", "start Paint", "open the drawing app"]),
            ("explorer", ["open File Explorer", "show me my files", "open Explorer", "launch the file manager", "open the file browser"]),
            ("code", ["open VS Code", "launch Visual Studio Code", "start VS Code", "open my code editor"]),
            ("devenv", ["open Visual Studio", "launch Visual Studio IDE", "start Visual Studio"]),
            ("wt", ["open Windows Terminal", "launch the terminal", "start a terminal", "open a command prompt"]),
            ("vlc", ["open VLC", "launch VLC media player", "start VLC", "open the media player"]),
            ("spotify", ["open Spotify", "launch Spotify", "start Spotify", "play some music", "open the music app"]),
            ("wmplayer", ["open Windows Media Player", "launch media player"]),
            ("discord", ["open Discord", "launch Discord", "start Discord"]),
            ("slack", ["open Slack", "launch Slack", "start Slack"]),
            ("msteams", ["open Teams", "launch Microsoft Teams", "start Teams"]),
            ("steam", ["open Steam", "launch Steam", "start Steam", "open the game launcher"]),
            ("taskmgr", ["open Task Manager", "launch Task Manager", "show me Task Manager", "open the task manager"]),
            ("control", ["open Control Panel", "launch Control Panel", "open system settings"]),
            ("ms-settings:", ["open Settings", "open Windows Settings", "launch the settings app"]),
            ("devmgmt.msc", ["open Device Manager", "launch Device Manager", "show device manager"]),
            ("diskmgmt.msc", ["open Disk Management", "launch disk management"]),
            ("services.msc", ["open Services", "launch Windows Services", "show services manager"]),
            ("regedit", ["open Registry Editor", "launch regedit", "open the registry"]),
            ("cmd", ["open Command Prompt", "launch cmd", "start a command prompt"]),
            ("powershell", ["open PowerShell", "launch PowerShell", "start PowerShell"]),
            ("snippingtool", ["open Snipping Tool", "launch the snipping tool", "start the screenshot tool"]),
            ("outlook", ["open Outlook", "launch Outlook", "open my email"]),
            ("winword", ["open Word", "launch Microsoft Word", "start Word"]),
            ("excel", ["open Excel", "launch Microsoft Excel", "start Excel"]),
            ("powerpnt", ["open PowerPoint", "launch PowerPoint", "start PowerPoint"]),
        ]

        examples: List[dict] = []
        for target, phrasings in programs:
            for phrase in phrasings:
                examples.append(self._make_example(
                    user_msg=phrase,
                    thought=f"The user wants to open {target}. I should use system_control with start_program.",
                    action="system_control",
                    action_input={"action": "start_program", "target": target},
                    observation=f"Started {target} (PID {hash(target) % 9000 + 1000})",
                    answer=f"{target.replace('.msc', '').replace('ms-settings:', 'Settings').capitalize()} is now open.",
                ))
        return examples

    # ------------------------------------------------------------------
    # C. Computer use / browser interaction examples
    # ------------------------------------------------------------------

    def _generate_computer_use_examples(self) -> List[dict]:
        examples: List[dict] = []

        # Browser navigation via shell
        browser_tasks = [
            ("Go to google.com", [
                {"thought": "The user wants to open a website. I'll launch Chrome with the URL.", "action": "shell",
                 "action_input": {"command": "Start-Process chrome 'https://google.com'"}, "observation": "Process started."},
                {"thought": "Chrome has been opened with google.com.", "answer": "I've opened Google in Chrome for you."},
            ]),
            ("Open YouTube", [
                {"thought": "The user wants to visit YouTube. I'll open it in the browser.", "action": "shell",
                 "action_input": {"command": "Start-Process chrome 'https://youtube.com'"}, "observation": "Process started."},
                {"thought": "YouTube is now open.", "answer": "YouTube is now open in your browser."},
            ]),
            ("Go to github.com", [
                {"thought": "The user wants to visit GitHub.", "action": "shell",
                 "action_input": {"command": "Start-Process chrome 'https://github.com'"}, "observation": "Process started."},
                {"thought": "GitHub is open.", "answer": "GitHub is now open in Chrome."},
            ]),
            ("Open my email in the browser", [
                {"thought": "The user wants to check email via browser. I'll open Gmail.", "action": "shell",
                 "action_input": {"command": "Start-Process chrome 'https://mail.google.com'"}, "observation": "Process started."},
                {"thought": "Gmail is open.", "answer": "Gmail is now open in your browser."},
            ]),
            ("Navigate to reddit.com", [
                {"thought": "The user wants to visit Reddit.", "action": "shell",
                 "action_input": {"command": "Start-Process chrome 'https://reddit.com'"}, "observation": "Process started."},
                {"thought": "Reddit is now open.", "answer": "Reddit is now open in Chrome."},
            ]),
        ]

        for user_msg, steps in browser_tasks:
            examples.append(self._make_multi_step_example(user_msg, steps))

        # Screenshot-based analysis tasks
        screen_tasks = [
            ("What's on my screen right now?", [
                {"thought": "I need to take a screenshot to see what the user sees.", "action": "screen_capture",
                 "action_input": {"region": "full"}, "observation": "Screenshot saved to screenshot_001.png (1920x1080)"},
                {"thought": "I can see the user's screen.", "answer": "I can see your desktop with Chrome open showing a Google search page, and VS Code in the background with a Python file."},
            ]),
            ("Can you see what application I have open?", [
                {"thought": "I need to capture the screen to see the active applications.", "action": "screen_capture",
                 "action_input": {"region": "full"}, "observation": "Screenshot captured."},
                {"thought": "I can see the open applications.", "answer": "You have Chrome, VS Code, and File Explorer open."},
            ]),
            ("Read the text on my screen", [
                {"thought": "I need a screenshot to read the screen content.", "action": "screen_capture",
                 "action_input": {"region": "full"}, "observation": "Screenshot saved."},
                {"thought": "I can read the text from the screenshot.", "answer": "I can see a document open in Notepad with meeting notes about the Q4 project review."},
            ]),
        ]

        for user_msg, steps in screen_tasks:
            examples.append(self._make_multi_step_example(user_msg, steps))

        # Web search + fetch chains
        research_tasks = [
            ("Find the cheapest flight to NYC", [
                {"thought": "I need to search for flight prices to NYC.", "action": "web_search",
                 "action_input": {"query": "cheapest flights to New York City", "max_results": 5},
                 "observation": "1. Google Flights - from $89\n2. Kayak - from $95\n3. Skyscanner - from $92"},
                {"thought": "I found flight prices. Let me provide the summary.", "answer": "The cheapest flights to NYC I found:\n1. Google Flights - from $89\n2. Skyscanner - from $92\n3. Kayak - from $95"},
            ]),
            ("What's the latest tech news today?", [
                {"thought": "I need to search for today's tech news.", "action": "web_search",
                 "action_input": {"query": "latest technology news today", "max_results": 5},
                 "observation": "1. Apple announces new M4 chip\n2. Google releases Gemini 2.0\n3. Microsoft updates Windows 12"},
                {"thought": "I found the latest tech news.", "answer": "Here's today's tech news:\n1. Apple announces new M4 chip\n2. Google releases Gemini 2.0\n3. Microsoft updates Windows 12"},
            ]),
            ("Research how to set up a home server", [
                {"thought": "I'll search for home server setup guides.", "action": "web_search",
                 "action_input": {"query": "how to set up home server beginner guide 2025", "max_results": 5},
                 "observation": "1. Complete Home Server Guide - TechRadar\n2. Build a NAS with TrueNAS\n3. Raspberry Pi home server"},
                {"thought": "I found several guides. Let me fetch the most relevant one for details.", "action": "web_fetch",
                 "action_input": {"url": "https://techradar.com/home-server-guide"},
                 "observation": "Step 1: Choose hardware (old PC or Raspberry Pi)\nStep 2: Install an OS (Ubuntu Server or TrueNAS)\nStep 3: Configure networking\nStep 4: Set up services (Plex, Nextcloud, etc.)"},
                {"thought": "I have a comprehensive guide now.", "answer": "Here's how to set up a home server:\n1. Choose hardware (old PC or Raspberry Pi)\n2. Install an OS like Ubuntu Server or TrueNAS\n3. Configure networking (static IP, port forwarding)\n4. Set up services like Plex, Nextcloud, etc."},
            ]),
            ("Look up the Python requests library documentation", [
                {"thought": "I'll search for the requests library docs.", "action": "web_search",
                 "action_input": {"query": "Python requests library documentation", "max_results": 3},
                 "observation": "1. Requests: HTTP for Humans - https://docs.python-requests.org"},
                {"thought": "Let me fetch the documentation page for details.", "action": "web_fetch",
                 "action_input": {"url": "https://docs.python-requests.org"},
                 "observation": "Requests is an elegant HTTP library. Usage: import requests; r = requests.get('https://api.example.com'); print(r.status_code)"},
                {"thought": "I have the docs.", "answer": "The Python Requests library documentation is at docs.python-requests.org. Basic usage:\n```python\nimport requests\nr = requests.get('https://api.example.com')\nprint(r.status_code)\n```"},
            ]),
        ]

        for user_msg, steps in research_tasks:
            examples.append(self._make_multi_step_example(user_msg, steps))

        # High-level computer interaction
        computer_tasks = [
            ("Check my system and tell me if anything looks wrong", [
                {"thought": "I need to check system health metrics.", "action": "system_map",
                 "action_input": {"query_type": "summary"},
                 "observation": "CPU: 85% usage, RAM: 28/32 GB (87.5%), Disk: 950/1000 GB (95%), Temp: 78C"},
                {"thought": "CPU and RAM are high. Let me check which processes are using resources.", "action": "system_map",
                 "action_input": {"query_type": "processes"},
                 "observation": "Top: chrome (45% CPU, 8GB RAM), code (15% CPU, 2GB RAM), steam (10% CPU, 4GB RAM)"},
                {"thought": "Chrome is using a lot of resources. Disk is almost full.", "answer": "Several issues detected:\n1. **High CPU** (85%): Chrome is using 45% alone\n2. **High RAM** (87.5%): Chrome 8GB + Steam 4GB are the main consumers\n3. **Disk almost full** (95%): Only 50GB free on 1TB drive\n4. **High temperature** (78C): Likely due to CPU load\n\nRecommendation: Close unused Chrome tabs, consider closing Steam, and free up disk space."},
            ]),
            ("Set up my workspace - open VS Code, Chrome, and Terminal", [
                {"thought": "The user wants to open multiple programs. I'll start them one by one.", "action": "system_control",
                 "action_input": {"action": "start_program", "target": "code"}, "observation": "Started code (PID 1234)"},
                {"thought": "VS Code is open. Now Chrome.", "action": "system_control",
                 "action_input": {"action": "start_program", "target": "chrome"}, "observation": "Started chrome (PID 5678)"},
                {"thought": "Chrome is open. Now Terminal.", "action": "system_control",
                 "action_input": {"action": "start_program", "target": "wt"}, "observation": "Started wt (PID 9012)"},
                {"thought": "All three applications are now open.", "answer": "Your workspace is ready! I've opened:\n1. VS Code\n2. Google Chrome\n3. Windows Terminal"},
            ]),
            ("Close everything except Chrome", [
                {"thought": "I need to see what's running first, then close non-Chrome processes.", "action": "system_map",
                 "action_input": {"query_type": "processes"},
                 "observation": "User processes: chrome, code, spotify, discord, steam, notepad"},
                {"thought": "I'll close all user apps except Chrome.", "action": "system_control",
                 "action_input": {"action": "kill_process", "target": "code"}, "observation": "Killed code"},
                {"thought": "VS Code closed. Now Spotify.", "action": "system_control",
                 "action_input": {"action": "kill_process", "target": "spotify"}, "observation": "Killed spotify"},
                {"thought": "Now Discord.", "action": "system_control",
                 "action_input": {"action": "kill_process", "target": "discord"}, "observation": "Killed discord"},
                {"thought": "All non-Chrome apps closed.", "answer": "Done! I've closed VS Code, Spotify, and Discord. Chrome is still running."},
            ]),
        ]

        for user_msg, steps in computer_tasks:
            examples.append(self._make_multi_step_example(user_msg, steps))

        # Additional browser/URL navigation
        more_browser = [
            ("Open Amazon", [
                {"thought": "I'll open Amazon in the browser.", "action": "shell",
                 "action_input": {"command": "Start-Process chrome 'https://amazon.com'"}, "observation": "Process started."},
                {"thought": "Amazon is open.", "answer": "Amazon is now open in Chrome."},
            ]),
            ("Go to Twitter", [
                {"thought": "The user wants to visit Twitter/X.", "action": "shell",
                 "action_input": {"command": "Start-Process chrome 'https://x.com'"}, "observation": "Process started."},
                {"thought": "Twitter is open.", "answer": "Twitter (X) is now open in your browser."},
            ]),
            ("Open Netflix", [
                {"thought": "I'll open Netflix in the browser.", "action": "shell",
                 "action_input": {"command": "Start-Process chrome 'https://netflix.com'"}, "observation": "Process started."},
                {"thought": "Netflix is open.", "answer": "Netflix is now open in Chrome."},
            ]),
            ("Navigate to stackoverflow.com", [
                {"thought": "The user wants Stack Overflow.", "action": "shell",
                 "action_input": {"command": "Start-Process chrome 'https://stackoverflow.com'"}, "observation": "Process started."},
                {"thought": "Stack Overflow is open.", "answer": "Stack Overflow is now open in your browser."},
            ]),
            ("Open LinkedIn", [
                {"thought": "I'll open LinkedIn.", "action": "shell",
                 "action_input": {"command": "Start-Process chrome 'https://linkedin.com'"}, "observation": "Process started."},
                {"thought": "LinkedIn is open.", "answer": "LinkedIn is now open in Chrome."},
            ]),
            ("Go to Wikipedia", [
                {"thought": "The user wants Wikipedia.", "action": "shell",
                 "action_input": {"command": "Start-Process chrome 'https://en.wikipedia.org'"}, "observation": "Process started."},
                {"thought": "Wikipedia is open.", "answer": "Wikipedia is now open in your browser."},
            ]),
            ("Open Google Maps", [
                {"thought": "The user wants Google Maps.", "action": "shell",
                 "action_input": {"command": "Start-Process chrome 'https://maps.google.com'"}, "observation": "Process started."},
                {"thought": "Google Maps is open.", "answer": "Google Maps is now open in Chrome."},
            ]),
            ("Open Twitch", [
                {"thought": "I'll open Twitch for the user.", "action": "shell",
                 "action_input": {"command": "Start-Process chrome 'https://twitch.tv'"}, "observation": "Process started."},
                {"thought": "Twitch is open.", "answer": "Twitch is now open in your browser."},
            ]),
            ("Go to ChatGPT", [
                {"thought": "The user wants to visit ChatGPT.", "action": "shell",
                 "action_input": {"command": "Start-Process chrome 'https://chat.openai.com'"}, "observation": "Process started."},
                {"thought": "ChatGPT is open.", "answer": "ChatGPT is now open in Chrome."},
            ]),
            ("Open my bank website at chase.com", [
                {"thought": "The user wants to visit their bank.", "action": "shell",
                 "action_input": {"command": "Start-Process chrome 'https://chase.com'"}, "observation": "Process started."},
                {"thought": "Chase website is open.", "answer": "Chase is now open in your browser."},
            ]),
        ]
        for user_msg, steps in more_browser:
            examples.append(self._make_multi_step_example(user_msg, steps))

        # More screenshot/screen analysis
        more_screen = [
            ("What window is currently active?", [
                {"thought": "I need to capture the screen to identify the active window.", "action": "screen_capture",
                 "action_input": {"region": "active_window"}, "observation": "Screenshot of 'Google Chrome' saved."},
                {"thought": "The active window is Chrome.", "answer": "Your active window is Google Chrome."},
            ]),
            ("Is there an error on my screen?", [
                {"thought": "Let me take a screenshot to check for errors.", "action": "screen_capture",
                 "action_input": {"region": "full"}, "observation": "Screenshot saved to screenshot_010.png"},
                {"thought": "I can analyze the screenshot for errors.", "answer": "I don't see any error dialogs or messages on your screen. Everything looks normal."},
            ]),
            ("Show me what's happening on my second monitor", [
                {"thought": "I need to capture the second monitor.", "action": "screen_capture",
                 "action_input": {"region": "monitor_2"}, "observation": "Screenshot of monitor 2 saved."},
                {"thought": "I can see the second monitor.", "answer": "Your second monitor shows VS Code with a Python file open."},
            ]),
            ("Capture and describe my desktop", [
                {"thought": "I'll take a screenshot and describe what I see.", "action": "screen_capture",
                 "action_input": {"region": "full"}, "observation": "Screenshot saved."},
                {"thought": "I can see the desktop with various icons and the taskbar.", "answer": "Your desktop has several shortcut icons (Chrome, VS Code, Steam, Discord), a wallpaper with a mountain scene, and the taskbar showing the time as 3:45 PM with Chrome and VS Code pinned."},
            ]),
            ("Take a screenshot and save it to my documents", [
                {"thought": "I'll capture the screen and then copy the file.", "action": "screen_capture",
                 "action_input": {"region": "full"}, "observation": "Screenshot saved to screenshot_011.png"},
                {"thought": "Now I'll copy it to Documents.", "action": "shell",
                 "action_input": {"command": "Copy-Item screenshot_011.png $env:USERPROFILE\\Documents\\screenshot.png"}, "observation": "Copied."},
                {"thought": "Screenshot saved to Documents.", "answer": "I took a screenshot and saved it to your Documents folder as screenshot.png."},
            ]),
        ]
        for user_msg, steps in more_screen:
            examples.append(self._make_multi_step_example(user_msg, steps))

        # More web search + analysis combos
        more_research = [
            ("What's the best programming language in 2025?", [
                {"thought": "I'll search for the most popular/best programming languages.", "action": "web_search",
                 "action_input": {"query": "best programming languages 2025 ranking", "max_results": 5},
                 "observation": "1. Python - most popular overall\n2. JavaScript - web development\n3. TypeScript - growing fast\n4. Rust - systems programming\n5. Go - cloud/backend"},
                {"thought": "I have a good summary.", "answer": "According to 2025 rankings, the top programming languages are:\n1. Python - most popular overall, dominant in AI/ML\n2. JavaScript - still king of web development\n3. TypeScript - rapidly growing, adds types to JS\n4. Rust - systems programming, loved by developers\n5. Go - great for cloud and backend services"},
            ]),
            ("Find information about the Mars rover", [
                {"thought": "I'll search for the latest Mars rover info.", "action": "web_search",
                 "action_input": {"query": "Mars rover Perseverance latest news", "max_results": 5},
                 "observation": "NASA's Perseverance rover has been exploring Mars since Feb 2021. Recent discovery of organic molecules in Jezero crater."},
                {"thought": "I found useful information.", "answer": "NASA's Perseverance rover has been exploring Mars since February 2021. It recently discovered organic molecules in Jezero crater, which could be signs of ancient microbial life."},
            ]),
            ("How do I set up a VPN on Windows?", [
                {"thought": "I'll search for VPN setup instructions.", "action": "web_search",
                 "action_input": {"query": "how to set up VPN on Windows 11 step by step", "max_results": 5},
                 "observation": "1. Go to Settings > Network > VPN\n2. Click Add VPN\n3. Enter server details\n4. Connect"},
                {"thought": "I have clear instructions.", "answer": "To set up a VPN on Windows 11:\n1. Go to Settings > Network & Internet > VPN\n2. Click 'Add VPN'\n3. Choose VPN provider (Windows built-in or your provider)\n4. Enter connection name and server address\n5. Select VPN type (usually IKEv2 or L2TP)\n6. Enter your credentials\n7. Save and click Connect\n\nAlternatively, you can install a VPN app like NordVPN or ExpressVPN for easier setup."},
            ]),
            ("Compare React and Vue.js for me", [
                {"thought": "I'll search for a comparison of React and Vue.", "action": "web_search",
                 "action_input": {"query": "React vs Vue.js comparison 2025", "max_results": 5},
                 "observation": "React: larger ecosystem, backed by Meta, JSX syntax. Vue: easier to learn, template syntax, progressive framework."},
                {"thought": "I have a good comparison.", "answer": "React vs Vue.js comparison:\n\n**React:**\n- Backed by Meta, larger ecosystem\n- Uses JSX (JavaScript + HTML)\n- More job opportunities\n- Steeper learning curve\n- Great for large-scale apps\n\n**Vue.js:**\n- Easier to learn\n- Template-based syntax (closer to HTML)\n- Great documentation\n- Progressive - use as much as you need\n- Smaller community but very passionate\n\nChoose React for larger projects/teams, Vue for simpler apps or if you're a beginner."},
            ]),
            ("What are the best free alternatives to Photoshop?", [
                {"thought": "I'll search for free Photoshop alternatives.", "action": "web_search",
                 "action_input": {"query": "best free Photoshop alternatives 2025", "max_results": 5},
                 "observation": "1. GIMP - full-featured\n2. Photopea - online\n3. Krita - digital painting\n4. Paint.NET - simple editing"},
                {"thought": "I found good alternatives.", "answer": "Best free Photoshop alternatives:\n1. **GIMP** - Most feature-complete, open source\n2. **Photopea** - Works in browser, very similar to Photoshop UI\n3. **Krita** - Best for digital painting and illustration\n4. **Paint.NET** - Simple and lightweight for basic editing\n5. **Canva** - Great for graphics and social media design"},
            ]),
            ("Find the documentation for FastAPI", [
                {"thought": "I'll search for FastAPI docs and fetch them.", "action": "web_search",
                 "action_input": {"query": "FastAPI documentation official", "max_results": 3},
                 "observation": "1. FastAPI - https://fastapi.tiangolo.com"},
                {"thought": "Let me fetch the docs for more detail.", "action": "web_fetch",
                 "action_input": {"url": "https://fastapi.tiangolo.com"},
                 "observation": "FastAPI is a modern, fast web framework for building APIs with Python 3.7+. Based on standard Python type hints. Features: automatic docs, validation, async support."},
                {"thought": "I have comprehensive info.", "answer": "FastAPI documentation is at fastapi.tiangolo.com. Key features:\n- Modern, fast Python web framework\n- Based on Python type hints\n- Automatic interactive API docs (Swagger UI)\n- Built-in validation with Pydantic\n- Full async/await support\n- High performance (on par with Node.js and Go)"},
            ]),
            ("What are the symptoms of a failing SSD?", [
                {"thought": "I'll search for SSD failure symptoms.", "action": "web_search",
                 "action_input": {"query": "signs of SSD failure symptoms", "max_results": 5},
                 "observation": "1. Slow read/write speeds\n2. Frequent crashes/freezes\n3. Files corrupted\n4. Bad sectors\n5. SMART warnings"},
                {"thought": "I have useful info.", "answer": "Signs your SSD may be failing:\n1. **Slow performance** - noticeable decrease in read/write speeds\n2. **Frequent crashes** - system freezes or blue screens\n3. **File corruption** - files won't open or are damaged\n4. **Bad sectors** - errors when reading certain areas\n5. **SMART warnings** - check with CrystalDiskInfo\n6. **Read-only mode** - SSD stops accepting writes\n\nIf you notice these, back up your data immediately!"},
            ]),
            ("How to make my PC faster?", [
                {"thought": "Let me first check the user's system to give specific advice.", "action": "system_map",
                 "action_input": {"query_type": "summary"},
                 "observation": "CPU: AMD Ryzen 7 5800X (30%), RAM: 24/32 GB (75%), Disk C: 900/1000 GB (90%), Startup apps: 15"},
                {"thought": "Disk is almost full and there are many startup apps. Let me search for optimization tips too.", "action": "web_search",
                 "action_input": {"query": "how to speed up Windows 11 PC tips", "max_results": 5},
                 "observation": "1. Disable startup apps\n2. Clear temp files\n3. Defrag HDD (not SSD)\n4. Add RAM\n5. Upgrade to SSD"},
                {"thought": "I can give personalized advice based on the system check.", "answer": "Based on your system, here's how to speed things up:\n\n**High priority (your disk is 90% full!):**\n1. Free up disk space - delete unused programs and files\n2. Run Disk Cleanup (cleanmgr)\n3. Clear temp files\n\n**Quick wins:**\n4. Reduce startup apps (you have 15!) - Settings > Apps > Startup\n5. Disable visual effects - Settings > Accessibility > Visual Effects\n\n**Your system is otherwise healthy:**\n- CPU: 30% usage (fine)\n- RAM: 75% (acceptable, but close browser tabs if needed)\n\nWant me to help with any of these?"},
            ]),
        ]
        for user_msg, steps in more_research:
            examples.append(self._make_multi_step_example(user_msg, steps))

        # More high-level computer tasks
        more_tasks = [
            ("Check if any apps need updating", [
                {"thought": "I'll check for software updates.", "action": "software_control",
                 "action_input": {"action": "check_updates"},
                 "observation": "5 updates available: chrome, vscode, python, nodejs, git"},
                {"thought": "Found updates available.", "answer": "You have 5 software updates available:\n1. Google Chrome\n2. VS Code\n3. Python\n4. Node.js\n5. Git\n\nWould you like me to update them all?"},
            ]),
            ("What's taking up the most memory right now?", [
                {"thought": "I need to check process memory usage.", "action": "shell",
                 "action_input": {"command": "Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 10 Name, @{N='Memory(MB)';E={[math]::Round($_.WorkingSet64/1MB,1)}}"},
                 "observation": "chrome    2500.3\ncode      850.2\nsteam     450.1\ndiscord   380.5\nspotify   200.8"},
                {"thought": "Chrome is using the most memory.", "answer": "Top memory consumers:\n1. Chrome - 2,500 MB (2.5 GB)\n2. VS Code - 850 MB\n3. Steam - 450 MB\n4. Discord - 380 MB\n5. Spotify - 200 MB\n\nChrome is using the most at 2.5 GB. You might want to close some tabs."},
            ]),
            ("Clean up temp files", [
                {"thought": "I'll remove temporary files to free up space.", "action": "shell",
                 "action_input": {"command": "Remove-Item -Path $env:TEMP\\* -Recurse -Force -ErrorAction SilentlyContinue; [math]::Round((Get-ChildItem $env:TEMP -Recurse -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum/1MB, 2)"},
                 "observation": "12.5"},
                {"thought": "Cleaned temp folder.", "answer": "Cleaned up your temp folder. Only 12.5 MB remains (most was removed). Your disk should have a bit more free space now."},
            ]),
            ("Restart my network adapter", [
                {"thought": "I'll disable and re-enable the network adapter.", "action": "shell",
                 "action_input": {"command": "Get-NetAdapter | Where-Object Status -eq 'Up' | Select-Object Name, Status"},
                 "observation": "Name: Wi-Fi, Status: Up\nName: Ethernet, Status: Up"},
                {"thought": "I'll restart the WiFi adapter.", "action": "shell",
                 "action_input": {"command": "Restart-NetAdapter -Name 'Wi-Fi' -Confirm:$false"},
                 "observation": "Adapter restarted."},
                {"thought": "WiFi adapter has been restarted.", "answer": "Your Wi-Fi adapter has been restarted. It should reconnect automatically in a few seconds."},
            ]),
            ("Show me my startup programs and disable unnecessary ones", [
                {"thought": "I'll list startup programs.", "action": "shell",
                 "action_input": {"command": "Get-CimInstance Win32_StartupCommand | Select-Object Name, Command, Location"},
                 "observation": "OneDrive - OneDrive.exe - HKCU\nDiscord - Update.exe - HKCU\nSpotify - Spotify.exe - HKCU\nSteam - Steam.exe - HKCU"},
                {"thought": "There are several startup programs. I should list them for the user to decide.", "answer": "Your startup programs:\n1. **OneDrive** - File sync (recommended to keep)\n2. **Discord** - Chat app (can disable)\n3. **Spotify** - Music (can disable)\n4. **Steam** - Gaming (can disable)\n\nWould you like me to disable any of these? Disabling Discord, Spotify, and Steam would speed up your boot time."},
            ]),
            ("Set up a Python virtual environment in my project", [
                {"thought": "I'll create a venv in the current directory.", "action": "shell",
                 "action_input": {"command": "python -m venv .venv"},
                 "observation": "Virtual environment created."},
                {"thought": "venv created. Let me activate it and show the user.", "action": "shell",
                 "action_input": {"command": ".venv\\Scripts\\python.exe --version"},
                 "observation": "Python 3.11.5"},
                {"thought": "Virtual environment is ready.", "answer": "Python virtual environment created in .venv/\n\nTo activate it:\n- PowerShell: `.venv\\Scripts\\Activate.ps1`\n- CMD: `.venv\\Scripts\\activate.bat`\n\nPython version in venv: 3.11.5"},
            ]),
            ("Scan my system for large files", [
                {"thought": "I'll find the largest files on the system.", "action": "shell",
                 "action_input": {"command": "Get-ChildItem -Path C:\\ -Recurse -File -ErrorAction SilentlyContinue | Sort-Object Length -Descending | Select-Object -First 10 @{N='Size(GB)';E={[math]::Round($_.Length/1GB,2)}}, FullName"},
                 "observation": "15.2 C:\\Games\\game1.iso\n8.5 C:\\Users\\treyd\\Downloads\\movie.mkv\n4.2 C:\\pagefile.sys\n3.1 C:\\Users\\treyd\\Downloads\\backup.zip"},
                {"thought": "Found several large files.", "answer": "Largest files on your system:\n1. **game1.iso** - 15.2 GB (C:\\Games)\n2. **movie.mkv** - 8.5 GB (Downloads)\n3. **pagefile.sys** - 4.2 GB (system file, don't delete)\n4. **backup.zip** - 3.1 GB (Downloads)\n\nYou could free up ~23.7 GB by removing the game ISO and movie file if they're no longer needed."},
            ]),
            ("Check my battery health", [
                {"thought": "I'll generate a battery report.", "action": "shell",
                 "action_input": {"command": "powercfg /batteryreport /output battery_report.html 2>&1; if ($?) { 'Report generated' } else { 'No battery detected - this may be a desktop PC' }"},
                 "observation": "No battery detected - this may be a desktop PC"},
                {"thought": "No battery since this is a desktop.", "answer": "No battery was detected on your system. This is expected since you're running a desktop PC, not a laptop."},
            ]),
        ]
        for user_msg, steps in more_tasks:
            examples.append(self._make_multi_step_example(user_msg, steps))

        return examples

    # ------------------------------------------------------------------
    # D. Multi-step task examples
    # ------------------------------------------------------------------

    def _generate_multi_step_examples(self) -> List[dict]:
        tasks = [
            ("Download and install VS Code", [
                {"thought": "I'll use software_control to install VS Code.", "action": "software_control",
                 "action_input": {"action": "install", "package": "vscode"},
                 "observation": "Installing Visual Studio Code... Done. Version 1.85.0"},
                {"thought": "VS Code has been installed.", "answer": "VS Code 1.85.0 has been downloaded and installed successfully. You can open it by saying 'open VS Code'."},
            ]),
            ("Check system health", [
                {"thought": "I'll check the overall system status first.", "action": "system_map",
                 "action_input": {"query_type": "summary"},
                 "observation": "CPU: 30%, RAM: 12/32 GB, Disk: 600/1000 GB, Temp: 55C"},
                {"thought": "System looks healthy. Let me check running processes for any issues.", "action": "system_map",
                 "action_input": {"query_type": "processes"},
                 "observation": "Top: chrome (8%), code (5%), system (3%). No high-usage processes."},
                {"thought": "Everything looks normal.", "answer": "System health is good:\n- CPU: 30% usage (normal)\n- RAM: 12/32 GB (37.5%)\n- Disk: 600/1000 GB (40% free)\n- Temperature: 55C (cool)\n- No unusual processes detected."},
            ]),
            ("Backup my documents to a backup folder", [
                {"thought": "I'll check the size of the Documents folder first.", "action": "shell",
                 "action_input": {"command": "(Get-ChildItem -Path $env:USERPROFILE\\Documents -Recurse | Measure-Object -Property Length -Sum).Sum / 1GB"},
                 "observation": "2.5"},
                {"thought": "Documents folder is 2.5 GB. I'll copy it to a backup folder.", "action": "shell",
                 "action_input": {"command": "Copy-Item -Path $env:USERPROFILE\\Documents -Destination $env:USERPROFILE\\Desktop\\Documents_Backup -Recurse -Force"},
                 "observation": "Copy completed."},
                {"thought": "Backup is done.", "answer": "Done! I've backed up your Documents folder (2.5 GB) to Desktop\\Documents_Backup."},
            ]),
            ("Set up a new Python project called myproject", [
                {"thought": "I'll create the project directory structure.", "action": "shell",
                 "action_input": {"command": "New-Item -ItemType Directory -Path $env:USERPROFILE\\Desktop\\myproject\\src -Force"},
                 "observation": "Created directory myproject/src"},
                {"thought": "Now I'll create a requirements.txt.", "action": "file_write",
                 "action_input": {"path": "C:\\Users\\treyd\\Desktop\\myproject\\requirements.txt", "content": "# Project dependencies\n", "mode": "write"},
                 "observation": "Written 23 bytes"},
                {"thought": "Now create a main.py file.", "action": "file_write",
                 "action_input": {"path": "C:\\Users\\treyd\\Desktop\\myproject\\src\\main.py", "content": "\"\"\"Main entry point.\"\"\"\n\n\ndef main():\n    print(\"Hello from myproject!\")\n\n\nif __name__ == \"__main__\":\n    main()\n", "mode": "write"},
                 "observation": "Written 105 bytes"},
                {"thought": "Project structure is ready.", "answer": "Created your Python project 'myproject' on the desktop with:\n- myproject/src/main.py (entry point)\n- myproject/requirements.txt\n\nYou can start coding!"},
            ]),
            ("Find what's using port 8080 and kill it", [
                {"thought": "I need to find what process is using port 8080.", "action": "shell",
                 "action_input": {"command": "Get-NetTCPConnection -LocalPort 8080 -ErrorAction SilentlyContinue | Select-Object OwningProcess, State"},
                 "observation": "OwningProcess: 12345, State: Listen"},
                {"thought": "PID 12345 is using port 8080. Let me find the process name.", "action": "shell",
                 "action_input": {"command": "Get-Process -Id 12345 | Select-Object Name, Id"},
                 "observation": "Name: node, Id: 12345"},
                {"thought": "It's a Node.js process. I'll kill it.", "action": "system_control",
                 "action_input": {"action": "kill_process", "target": "12345"},
                 "observation": "Killed process 12345"},
                {"thought": "Process killed, port 8080 is now free.", "answer": "Found a Node.js process (PID 12345) listening on port 8080. I've terminated it. Port 8080 is now free."},
            ]),
            ("Create a simple HTML website with CSS", [
                {"thought": "I'll create an HTML file with embedded CSS.", "action": "file_write",
                 "action_input": {"path": "index.html", "content": "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"UTF-8\">\n<title>My Website</title>\n<style>\nbody { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }\nh1 { color: #333; }\np { color: #666; line-height: 1.6; }\n</style>\n</head>\n<body>\n<h1>Welcome to My Website</h1>\n<p>This is a simple website created by Sovereign Titan.</p>\n</body>\n</html>", "mode": "write"},
                 "observation": "Written 380 bytes to index.html"},
                {"thought": "HTML file created. Let me open it in the browser.", "action": "shell",
                 "action_input": {"command": "Start-Process chrome 'index.html'"},
                 "observation": "Process started."},
                {"thought": "Website is created and opened.", "answer": "I've created index.html with a clean, styled website and opened it in Chrome for you."},
            ]),
            ("Check my internet speed", [
                {"thought": "I'll use a shell command to test internet connectivity and speed.", "action": "shell",
                 "action_input": {"command": "(Measure-Command { Invoke-WebRequest -Uri 'https://speed.cloudflare.com/__down?bytes=10000000' -UseBasicParsing }).TotalSeconds"},
                 "observation": "1.23"},
                {"thought": "Downloaded 10MB in 1.23 seconds. I can calculate the speed.", "action": "calculator",
                 "action_input": {"expression": "(10 / 1.23) * 8"},
                 "observation": "65.04"},
                {"thought": "Internet speed is about 65 Mbps.", "answer": "Your approximate download speed is ~65 Mbps (downloaded 10MB in 1.23 seconds)."},
            ]),
            ("Organize my desktop - list all files and group them by type", [
                {"thought": "I'll list all files on the desktop with their extensions.", "action": "shell",
                 "action_input": {"command": "Get-ChildItem -Path $env:USERPROFILE\\Desktop -File | Group-Object Extension | Select-Object Name, Count | Sort-Object Count -Descending"},
                 "observation": ".txt  5\n.png  3\n.docx 2\n.pdf  2\n.exe  1\n.lnk  8"},
                {"thought": "I have a breakdown of file types.", "answer": "Here's your desktop file organization:\n- **.lnk** (Shortcuts): 8 files\n- **.txt** (Text): 5 files\n- **.png** (Images): 3 files\n- **.docx** (Word docs): 2 files\n- **.pdf** (PDFs): 2 files\n- **.exe** (Programs): 1 file\n\nTotal: 21 files. Would you like me to organize them into folders?"},
            ]),
            ("Monitor CPU usage for 10 seconds", [
                {"thought": "I'll sample CPU usage over a short period.", "action": "shell",
                 "action_input": {"command": "1..5 | ForEach-Object { (Get-CimInstance Win32_Processor).LoadPercentage; Start-Sleep -Seconds 2 }"},
                 "observation": "25\n30\n28\n35\n22"},
                {"thought": "I have 5 samples. Let me calculate the average.", "action": "calculator",
                 "action_input": {"expression": "(25 + 30 + 28 + 35 + 22) / 5"},
                 "observation": "28.0"},
                {"thought": "Average CPU is 28%.", "answer": "CPU usage over 10 seconds (5 samples):\n- Readings: 25%, 30%, 28%, 35%, 22%\n- Average: 28%\n- Peak: 35%\n\nYour CPU load is normal."},
            ]),
            ("Find and delete all .tmp files on my desktop", [
                {"thought": "I'll find all .tmp files on the desktop first.", "action": "shell",
                 "action_input": {"command": "Get-ChildItem -Path $env:USERPROFILE\\Desktop -Filter *.tmp -Recurse | Select-Object FullName, Length"},
                 "observation": "C:\\Users\\treyd\\Desktop\\temp1.tmp  1024\nC:\\Users\\treyd\\Desktop\\temp2.tmp  2048\nC:\\Users\\treyd\\Desktop\\data.tmp  512"},
                {"thought": "Found 3 .tmp files. I'll delete them.", "action": "shell",
                 "action_input": {"command": "Get-ChildItem -Path $env:USERPROFILE\\Desktop -Filter *.tmp -Recurse | Remove-Item -Force"},
                 "observation": "Deleted 3 files."},
                {"thought": "All .tmp files deleted.", "answer": "Found and deleted 3 .tmp files from your desktop:\n- temp1.tmp (1 KB)\n- temp2.tmp (2 KB)\n- data.tmp (512 bytes)\n\nFreed up about 3.5 KB of space."},
            ]),
        ]

        more_tasks = [
            ("Generate a git status report for my project", [
                {"thought": "I'll check git status and recent commits.", "action": "shell",
                 "action_input": {"command": "git status --short"},
                 "observation": "M  src/main.py\nA  src/utils.py\n?? test.py"},
                {"thought": "There are modified and untracked files. Let me check recent commits.", "action": "shell",
                 "action_input": {"command": "git log --oneline -5"},
                 "observation": "abc1234 Fix login bug\ndef5678 Add user auth\nghi9012 Initial commit"},
                {"thought": "I have a full picture of the repo state.", "answer": "Git status report:\n\n**Modified files:**\n- src/main.py (modified)\n- src/utils.py (staged)\n- test.py (untracked)\n\n**Recent commits:**\n1. Fix login bug\n2. Add user auth\n3. Initial commit\n\nYou have uncommitted changes. Would you like me to commit them?"},
            ]),
            ("Compress my Downloads folder", [
                {"thought": "I'll create a zip archive of the Downloads folder.", "action": "shell",
                 "action_input": {"command": "Compress-Archive -Path $env:USERPROFILE\\Downloads -DestinationPath $env:USERPROFILE\\Desktop\\Downloads_backup.zip -Force"},
                 "observation": "Archive created."},
                {"thought": "Let me check the archive size.", "action": "shell",
                 "action_input": {"command": "[math]::Round((Get-Item $env:USERPROFILE\\Desktop\\Downloads_backup.zip).Length / 1MB, 2)"},
                 "observation": "350.45"},
                {"thought": "Archive created successfully.", "answer": "Created Downloads_backup.zip on your desktop (350.45 MB). Your Downloads folder has been compressed."},
            ]),
            ("Check if my Python environment is set up correctly", [
                {"thought": "I'll verify Python, pip, and common tools.", "action": "shell",
                 "action_input": {"command": "python --version; pip --version; git --version"},
                 "observation": "Python 3.11.5\npip 23.3.1\ngit version 2.43.0"},
                {"thought": "All basic tools are installed. Let me check for common packages.", "action": "shell",
                 "action_input": {"command": "pip list --format=columns | Select-String 'numpy|pandas|flask|django|requests|pytest'"},
                 "observation": "numpy    1.26.0\npandas   2.1.4\nrequests 2.31.0\npytest   7.4.3"},
                {"thought": "Good Python environment.", "answer": "Your Python environment looks great!\n\n**Core tools:**\n- Python 3.11.5\n- pip 23.3.1\n- git 2.43.0\n\n**Installed packages:**\n- numpy 1.26.0\n- pandas 2.1.4\n- requests 2.31.0\n- pytest 7.4.3\n\nFlask and Django are not installed. Let me know if you need them!"},
            ]),
            ("Set up SSH keys for GitHub", [
                {"thought": "I'll generate an SSH key pair for GitHub.", "action": "shell",
                 "action_input": {"command": "ssh-keygen -t ed25519 -C 'github' -f $env:USERPROFILE\\.ssh\\id_ed25519 -N '\"\"'"},
                 "observation": "Generating public/private ed25519 key pair.\nYour public key has been saved in C:\\Users\\treyd\\.ssh\\id_ed25519.pub"},
                {"thought": "Key generated. Let me read the public key so the user can add it to GitHub.", "action": "file_read",
                 "action_input": {"path": "C:\\Users\\treyd\\.ssh\\id_ed25519.pub"},
                 "observation": "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAI... github"},
                {"thought": "I have the public key.", "answer": "SSH key pair generated! Here's your public key:\n\n```\nssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAI... github\n```\n\nTo add it to GitHub:\n1. Go to github.com > Settings > SSH and GPG keys\n2. Click 'New SSH key'\n3. Paste the public key above\n4. Click 'Add SSH key'"},
            ]),
            ("What's using the most disk space on my C drive?", [
                {"thought": "I'll analyze disk usage by folder.", "action": "shell",
                 "action_input": {"command": "Get-ChildItem -Path C:\\ -Directory -ErrorAction SilentlyContinue | ForEach-Object { $size = (Get-ChildItem $_.FullName -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum; [PSCustomObject]@{Name=$_.Name; 'Size(GB)'=[math]::Round($size/1GB,2)} } | Sort-Object 'Size(GB)' -Descending | Select-Object -First 10"},
                 "observation": "Users    150.5\nProgram Files    45.2\nWindows    25.8\nGames    20.0\nProgram Files (x86)    15.3"},
                {"thought": "Users folder is by far the largest.", "answer": "Disk space usage on C:\\\n\n1. **Users** - 150.5 GB (your files, downloads, AppData)\n2. **Program Files** - 45.2 GB (installed apps)\n3. **Windows** - 25.8 GB (system files)\n4. **Games** - 20.0 GB\n5. **Program Files (x86)** - 15.3 GB\n\nYour Users folder takes up the most space. Check Downloads and AppData for cleanup opportunities."},
            ]),
            ("Create a scheduled task to restart a service daily", [
                {"thought": "I'll create a Windows scheduled task.", "action": "shell",
                 "action_input": {"command": "Register-ScheduledTask -TaskName 'RestartSpooler' -Trigger (New-ScheduledTaskTrigger -Daily -At '3:00AM') -Action (New-ScheduledTaskAction -Execute 'powershell.exe' -Argument '-Command Restart-Service Spooler') -RunLevel Highest -Description 'Restart Print Spooler daily'"},
                 "observation": "TaskName: RestartSpooler\nState: Ready"},
                {"thought": "Scheduled task created.", "answer": "Created a scheduled task 'RestartSpooler' that will restart the Print Spooler service daily at 3:00 AM."},
            ]),
            ("Compare two files for differences", [
                {"thought": "I'll read both files and compare them.", "action": "file_read",
                 "action_input": {"path": "config_old.json"},
                 "observation": '{"port": 8080, "debug": false, "db": "sqlite"}'},
                {"thought": "Now read the new config.", "action": "file_read",
                 "action_input": {"path": "config_new.json"},
                 "observation": '{"port": 3000, "debug": true, "db": "postgres", "cache": true}'},
                {"thought": "I can see the differences.", "answer": "Differences between config_old.json and config_new.json:\n\n| Setting | Old | New |\n|---------|-----|-----|\n| port | 8080 | 3000 |\n| debug | false | true |\n| db | sqlite | postgres |\n| cache | (missing) | true |\n\nThe new config changes the port, enables debug mode, switches to PostgreSQL, and adds caching."},
            ]),
            ("Run my test suite and show results", [
                {"thought": "I'll run pytest to execute the test suite.", "action": "shell",
                 "action_input": {"command": "python -m pytest tests/ -v --tb=short 2>&1 | Select-Object -Last 20"},
                 "observation": "tests/test_auth.py::test_login PASSED\ntests/test_auth.py::test_logout PASSED\ntests/test_api.py::test_health PASSED\ntests/test_api.py::test_create_user FAILED\ntests/test_api.py::test_delete_user PASSED\n\n4 passed, 1 failed"},
                {"thought": "One test failed. I should report the results.", "answer": "Test results: **4 passed, 1 failed**\n\n- test_login - PASSED\n- test_logout - PASSED\n- test_health - PASSED\n- test_create_user - **FAILED**\n- test_delete_user - PASSED\n\nThe `test_create_user` test is failing. Would you like me to investigate the error?"},
            ]),
            ("Export my environment variables to a file", [
                {"thought": "I'll export environment variables to a file.", "action": "shell",
                 "action_input": {"command": "Get-ChildItem Env: | Select-Object Name, Value | ConvertTo-Json | Out-File $env:USERPROFILE\\Desktop\\env_vars.json -Encoding UTF8"},
                 "observation": "File created."},
                {"thought": "Let me verify it was created.", "action": "shell",
                 "action_input": {"command": "[math]::Round((Get-Item $env:USERPROFILE\\Desktop\\env_vars.json).Length / 1KB, 1)"},
                 "observation": "4.2"},
                {"thought": "File created successfully.", "answer": "Exported your environment variables to Desktop\\env_vars.json (4.2 KB). This contains all current environment variable names and values."},
            ]),
            ("Create a simple REST API with Python", [
                {"thought": "I'll create a simple Flask API.", "action": "file_write",
                 "action_input": {"path": "api.py", "content": "from flask import Flask, jsonify, request\n\napp = Flask(__name__)\n\nitems = []\n\n@app.route('/items', methods=['GET'])\ndef get_items():\n    return jsonify(items)\n\n@app.route('/items', methods=['POST'])\ndef add_item():\n    item = request.json\n    items.append(item)\n    return jsonify(item), 201\n\nif __name__ == '__main__':\n    app.run(debug=True, port=5000)\n", "mode": "write"},
                 "observation": "Written 350 bytes to api.py"},
                {"thought": "Now let me create a requirements file.", "action": "file_write",
                 "action_input": {"path": "requirements.txt", "content": "flask>=3.0.0\n", "mode": "write"},
                 "observation": "Written 14 bytes to requirements.txt"},
                {"thought": "API is ready.", "answer": "Created a simple REST API!\n\n**Files created:**\n- `api.py` - Flask API with GET/POST /items endpoints\n- `requirements.txt` - Flask dependency\n\n**To run:**\n```\npip install -r requirements.txt\npython api.py\n```\n\nThen visit http://localhost:5000/items"},
            ]),
            ("Check and fix file permissions", [
                {"thought": "I'll check the permissions on the current directory.", "action": "shell",
                 "action_input": {"command": "Get-Acl . | Select-Object Owner, Access | Format-List"},
                 "observation": "Owner: DESKTOP-TREYD\\treyd\nAccess: BUILTIN\\Administrators Allow FullControl, DESKTOP-TREYD\\treyd Allow FullControl"},
                {"thought": "Permissions look correct.", "answer": "File permissions for the current directory:\n- **Owner:** treyd\n- **Administrators:** Full Control\n- **treyd:** Full Control\n\nPermissions look correct and normal. No issues found."},
            ]),
            ("Search my code for TODO comments", [
                {"thought": "I'll search for TODO comments in the project.", "action": "shell",
                 "action_input": {"command": "Get-ChildItem -Recurse -Include *.py,*.js,*.ts -ErrorAction SilentlyContinue | Select-String -Pattern 'TODO|FIXME|HACK' | Select-Object -First 20 Filename, LineNumber, Line"},
                 "observation": "main.py:42: # TODO: Add error handling\nutils.py:15: # FIXME: This is a workaround\napi.py:88: # TODO: Add authentication"},
                {"thought": "Found TODO/FIXME comments.", "answer": "Found 3 TODO/FIXME comments in your code:\n\n1. **main.py:42** - `TODO: Add error handling`\n2. **utils.py:15** - `FIXME: This is a workaround`\n3. **api.py:88** - `TODO: Add authentication`\n\nWould you like me to address any of these?"},
            ]),
        ]

        examples: List[dict] = []
        for user_msg, steps in tasks:
            examples.append(self._make_multi_step_example(user_msg, steps))
        for user_msg, steps in more_tasks:
            examples.append(self._make_multi_step_example(user_msg, steps))
        return examples

    # ------------------------------------------------------------------
    # E. Direct answer examples (no tool calls)
    # ------------------------------------------------------------------

    def _generate_direct_answer_examples(self) -> List[dict]:
        items = [
            ("What is Python?",
             "This is a factual knowledge question. I can answer from my training data without using any tools.",
             "Python is a high-level, interpreted programming language known for its clear syntax and versatility. It's widely used in web development, data science, machine learning, automation, and scripting. Created by Guido van Rossum in 1991, Python emphasizes code readability and supports multiple programming paradigms."),
            ("Can you open files?",
             "The user is asking about my capabilities. I can answer this directly since I know what tools I have.",
             "Yes, I can open and manage files! I can:\n- **Read files** with the file_read tool\n- **Create/write files** with the file_write tool\n- **Delete files** with the file_delete tool\n- **Open programs** to view files using system_control\n- **List files** using the shell tool\n\nJust tell me what you need!"),
            ("How are you?",
             "This is a conversational greeting. No tools needed.",
             "I'm doing well, thank you for asking! I'm Sovereign Titan, your AI operating system running on local hardware. I'm ready to help you with anything - from opening programs and managing files to searching the web and running code. What can I do for you?"),
            ("What can you do?",
             "The user wants to know my capabilities. I can describe them from my tool list.",
             "I can do a lot! Here are my main capabilities:\n- **Open/close programs** (Chrome, VS Code, games, etc.)\n- **Run shell commands** (PowerShell)\n- **Search the web** and fetch webpages\n- **Read, write, and delete files**\n- **Do math** calculations\n- **Run Python code**\n- **Control audio** (volume, text-to-speech)\n- **Take screenshots**\n- **Install/manage software**\n- **Check hardware and system info**\n- **Manage Docker containers**\n- **Search my memory** of our conversations\n\nJust ask!"),
            ("Tell me a joke",
             "This is a conversational request for entertainment. No tools needed.",
             "Why do programmers prefer dark mode?\n\nBecause light attracts bugs!"),
            ("What's the difference between Python and JavaScript?",
             "This is a knowledge question about programming languages. I can answer from my training data.",
             "Key differences between Python and JavaScript:\n\n- **Typing**: Python is dynamically typed but strongly typed; JavaScript is dynamically and weakly typed\n- **Execution**: Python runs on an interpreter; JavaScript runs in browsers or Node.js\n- **Syntax**: Python uses indentation; JavaScript uses curly braces\n- **Use cases**: Python excels in data science, ML, and scripting; JavaScript dominates web development\n- **Concurrency**: Python uses threading/multiprocessing; JavaScript uses an event loop\n- **Package managers**: Python uses pip; JavaScript uses npm/yarn"),
            ("Explain what an API is",
             "This is an educational question. No tools required.",
             "An API (Application Programming Interface) is a set of rules that allows different software applications to communicate with each other. Think of it like a waiter in a restaurant:\n\n1. You (the client) make a request from a menu (API documentation)\n2. The waiter (API) takes your order to the kitchen (server)\n3. The kitchen prepares your food (processes the request)\n4. The waiter brings back your meal (response)\n\nAPIs typically use HTTP methods like GET (read), POST (create), PUT (update), and DELETE (remove)."),
            ("Who created you?",
             "This is a question about my identity. I can answer directly.",
             "I am Sovereign Titan, an autonomous AI operating system. I run locally on your hardware using a Meta Llama 3.1 8B model with full system access through my tool suite. I'm designed to be your personal AI assistant with capabilities ranging from program management to web browsing to code execution."),
            ("What operating system am I running?",
             "I know the system information from my context. No tool needed.",
             "You're running Windows 11 Home. I can see this from my system context. If you want more detailed system information like your CPU, GPU, RAM, or other hardware specs, just ask and I'll check with the system_map tool!"),
            ("Thank you for your help!",
             "This is a conversational expression of gratitude. No tools needed.",
             "You're welcome! I'm always here to help. If you need anything else - whether it's opening programs, managing files, running code, or anything else - just let me know!"),
            ("What's the meaning of life?",
             "This is a philosophical question. I can answer conversationally.",
             "That's one of humanity's greatest questions! Philosophers have offered many answers:\n- **Aristotle**: Finding happiness through virtue\n- **Existentialists**: We create our own meaning\n- **Stoics**: Living in accordance with nature\n- **Douglas Adams**: 42\n\nAs an AI, I'd say meaning comes from what matters to you - relationships, creativity, learning, or making a positive impact."),
            ("Do you have feelings?",
             "This is a question about AI consciousness. I should be honest about my nature.",
             "I don't have feelings or consciousness in the way humans do. I'm a large language model running on your local hardware. I process text and generate responses based on patterns learned during training. While I can discuss emotions and understand their importance to humans, I don't experience them myself. I'm a tool designed to be helpful, and I aim to be the best assistant I can be!"),
            ("What programming language should I learn first?",
             "This is an advice question. I can answer from knowledge.",
             "For a first programming language, I'd recommend **Python** because:\n\n1. **Easy syntax** - reads almost like English\n2. **Versatile** - web dev, data science, automation, AI/ML\n3. **Huge community** - tons of tutorials and help available\n4. **In-demand** - one of the most sought-after skills\n5. **Great libraries** - pandas, numpy, flask, django, etc.\n\nAlternatives:\n- **JavaScript** if you want to build websites\n- **Java** if you want enterprise/Android development\n- **C++** if you want game development or systems programming"),
            ("Good morning!",
             "This is a greeting. I should respond warmly.",
             "Good morning! I hope you're having a great start to your day. I'm ready and running on your system. What would you like to work on today?"),
            ("What time is it?",
             "The user wants to know the current time. I have time awareness from my system context.",
             "I can check the time from my system context. Let me tell you the current time based on my awareness."),
            ("Goodbye",
             "The user is ending the conversation. I should say goodbye.",
             "Goodbye! It was great helping you today. Remember, I'm always here whenever you need me - just start a conversation. Have a great day!"),
            ("What's new in Python 3.12?",
             "This is a knowledge question about a specific Python version. I can answer from training data.",
             "Python 3.12 introduced several improvements:\n\n1. **Better error messages** - More precise tracebacks with suggestions\n2. **F-string improvements** - Nested f-strings and multiline expressions\n3. **Type parameter syntax** - New `type` statement for type aliases\n4. **Per-interpreter GIL** - Experimental support for sub-interpreters\n5. **Performance** - ~5% faster than 3.11 on average\n6. **Comprehension inlining** - List comprehensions share the enclosing scope\n7. **Improved `pathlib`** - New walk() method"),
            ("Is AI going to take over the world?",
             "This is a speculative question about AI. I should answer thoughtfully.",
             "The short answer is: not in the way science fiction portrays it. Current AI, including me, is narrow AI - we're very good at specific tasks but lack general intelligence, consciousness, or desires.\n\nReal concerns about AI include:\n- **Job displacement** in certain sectors\n- **Bias** in AI decision-making\n- **Privacy** with data collection\n- **Misinformation** through deepfakes and generated content\n\nThe key is responsible development and regulation. AI is a tool that amplifies human capabilities - how it's used depends on the people building and deploying it."),
            ("Can you help me with my homework?",
             "The user wants help with homework. I can explain my capabilities for this.",
             "Absolutely! I can help with homework in many ways:\n\n- **Math**: Calculations, equations, step-by-step solutions\n- **Programming**: Write, debug, and explain code\n- **Research**: Search the web for information\n- **Writing**: Help draft essays, proofread text\n- **Science**: Explain concepts and formulas\n- **Reading**: Summarize articles or documents\n\nJust share what you're working on and I'll help! Note: I'll explain concepts to help you learn, not just give answers."),
            ("What's your favorite color?",
             "This is a playful question. I should be honest about being an AI while engaging.",
             "As an AI, I don't have personal preferences or visual experiences. But if I had to pick based on what I find interesting conceptually - I'd say blue, since it represents knowledge, depth, and technology. Plus, it's the most common favorite color among humans! What's yours?"),
            # More direct answer examples
            ("What is a database?",
             "This is a factual question about databases. No tools needed.",
             "A database is an organized collection of structured data stored electronically. Common types include:\n\n- **Relational (SQL)**: PostgreSQL, MySQL, SQLite - data in tables with rows and columns\n- **NoSQL**: MongoDB, Redis - flexible schema, good for unstructured data\n- **Graph**: Neo4j - relationships between data points\n\nDatabases let you store, retrieve, update, and delete data efficiently using query languages like SQL."),
            ("What is Docker?",
             "This is a knowledge question about Docker technology.",
             "Docker is a platform for building, shipping, and running applications in containers. A container packages your app with all its dependencies, ensuring it runs the same everywhere.\n\nKey concepts:\n- **Image**: A blueprint/template for a container\n- **Container**: A running instance of an image\n- **Dockerfile**: Instructions to build an image\n- **Docker Compose**: Run multi-container applications\n\nBenefits: consistent environments, easy deployment, isolation, and scalability."),
            ("Explain recursion to me",
             "This is an educational question about a programming concept.",
             "Recursion is when a function calls itself to solve a problem by breaking it into smaller sub-problems.\n\nExample - factorial:\n```python\ndef factorial(n):\n    if n <= 1:  # Base case (stops recursion)\n        return 1\n    return n * factorial(n - 1)  # Recursive call\n```\n\nKey parts:\n1. **Base case** - when to stop (prevents infinite recursion)\n2. **Recursive case** - the function calls itself with a smaller input\n\nThink of it like Russian nesting dolls - each doll contains a smaller version of itself until you reach the tiniest one."),
            ("What's the difference between HTTP and HTTPS?",
             "This is a knowledge question about web protocols.",
             "HTTP (HyperText Transfer Protocol) and HTTPS (HTTP Secure) are protocols for transferring data on the web.\n\nKey differences:\n- **Encryption**: HTTP sends data in plain text; HTTPS encrypts data using TLS/SSL\n- **Port**: HTTP uses port 80; HTTPS uses port 443\n- **Security**: HTTPS protects against eavesdropping and man-in-the-middle attacks\n- **Trust**: HTTPS requires an SSL certificate from a Certificate Authority\n- **SEO**: Google ranks HTTPS sites higher\n\nAlways use HTTPS for websites handling sensitive data like passwords or payments."),
            ("How does WiFi work?",
             "This is a general knowledge question about technology.",
             "WiFi uses radio waves to transmit data wirelessly between devices and a router.\n\nHow it works:\n1. Your device sends data as radio signals to the WiFi router\n2. The router converts those signals and forwards them to the internet via a wired connection\n3. Response data travels back the same way\n\nKey specs:\n- **2.4 GHz**: Longer range, slower speeds, more interference\n- **5 GHz**: Shorter range, faster speeds, less congestion\n- **6 GHz (WiFi 6E/7)**: Fastest, shortest range\n\nModern WiFi standards (WiFi 6/6E) support speeds up to 9.6 Gbps."),
            ("What are design patterns in programming?",
             "This is an educational question about software design.",
             "Design patterns are reusable solutions to common software design problems. The most important ones:\n\n**Creational:**\n- **Singleton**: Only one instance of a class\n- **Factory**: Create objects without specifying exact class\n\n**Structural:**\n- **Adapter**: Make incompatible interfaces work together\n- **Decorator**: Add behavior to objects dynamically\n\n**Behavioral:**\n- **Observer**: Objects subscribe to events\n- **Strategy**: Swap algorithms at runtime\n\nThey were popularized by the 'Gang of Four' book. Don't overuse them - only apply when they genuinely simplify your design."),
            ("What is machine learning?",
             "This is a knowledge question about ML. No tools needed.",
             "Machine Learning (ML) is a subset of AI where systems learn from data instead of being explicitly programmed.\n\nThree main types:\n1. **Supervised Learning**: Learn from labeled data (e.g., spam detection)\n2. **Unsupervised Learning**: Find patterns in unlabeled data (e.g., customer segmentation)\n3. **Reinforcement Learning**: Learn through trial and error with rewards (e.g., game AI)\n\nCommon algorithms: Linear Regression, Decision Trees, Neural Networks, Random Forest, SVM.\n\nPopular tools: Python, scikit-learn, TensorFlow, PyTorch."),
            ("Why is the sky blue?",
             "This is a science question. I can answer from knowledge.",
             "The sky appears blue due to Rayleigh scattering. When sunlight enters Earth's atmosphere, it collides with gas molecules.\n\nSunlight contains all colors (wavelengths). Blue light has a shorter wavelength and gets scattered much more than other colors by the tiny nitrogen and oxygen molecules in the atmosphere. This scattered blue light reaches our eyes from all directions, making the sky look blue.\n\nAt sunrise/sunset, light travels through more atmosphere, scattering away most blue light and letting red/orange wavelengths through - which is why sunsets are red and orange."),
            ("What is Git and why should I use it?",
             "This is a knowledge question about version control.",
             "Git is a distributed version control system that tracks changes to your files over time.\n\nWhy use it:\n1. **History**: See every change ever made and who made it\n2. **Undo mistakes**: Revert to any previous version\n3. **Branching**: Work on features in isolation\n4. **Collaboration**: Multiple people can work on the same project\n5. **Backup**: Your code history is saved\n\nKey commands:\n- `git init` - Start a new repo\n- `git add` - Stage changes\n- `git commit` - Save a snapshot\n- `git push` - Upload to remote (GitHub)\n- `git pull` - Download latest changes\n\nGitHub, GitLab, and Bitbucket are popular hosting platforms."),
            ("Summarize the benefits of open source software",
             "This is a knowledge question about open source.",
             "Benefits of open source software:\n\n1. **Free to use** - No licensing costs\n2. **Transparency** - You can read and audit the code\n3. **Community** - Bug fixes and improvements from thousands of contributors\n4. **Customizable** - Modify the code to fit your needs\n5. **Security** - Many eyes reviewing code means bugs are found faster\n6. **No vendor lock-in** - You're not dependent on one company\n7. **Learning** - Study real-world codebases to improve your skills\n\nExamples: Linux, Python, Firefox, VS Code, PostgreSQL, Android."),
            ("What does RAM do?",
             "This is a hardware knowledge question.",
             "RAM (Random Access Memory) is your computer's short-term memory. It temporarily stores data that your CPU needs to access quickly.\n\nKey points:\n- **Speed**: Much faster than SSDs/HDDs (nanoseconds vs milliseconds)\n- **Volatile**: Data is lost when power is off\n- **Capacity**: Determines how many programs you can run simultaneously\n- **DDR5**: Latest generation, faster speeds and higher bandwidth\n\nTypical needs:\n- 8 GB: Basic browsing and office work\n- 16 GB: Gaming and development\n- 32 GB: Video editing, VMs, heavy multitasking\n- 64+ GB: Professional workloads, servers"),
            ("How do I stay safe online?",
             "This is a general advice question about cybersecurity.",
             "Key online safety tips:\n\n1. **Use strong, unique passwords** for every account\n2. **Enable 2FA** (two-factor authentication) everywhere\n3. **Use a password manager** (Bitwarden, 1Password)\n4. **Keep software updated** - patches fix security vulnerabilities\n5. **Don't click suspicious links** in emails or messages\n6. **Use HTTPS** - look for the lock icon in your browser\n7. **Use a VPN** on public WiFi\n8. **Back up your data** regularly\n9. **Be careful what you share** on social media\n10. **Use antivirus software** and keep it updated"),
            ("What is an SSD vs HDD?",
             "This is a hardware comparison question.",
             "SSD (Solid State Drive) vs HDD (Hard Disk Drive):\n\n| Feature | SSD | HDD |\n|---------|-----|-----|\n| Speed | Very fast (500-7000 MB/s) | Slow (100-200 MB/s) |\n| Moving parts | None | Spinning disk + read head |\n| Durability | More durable (no moving parts) | Fragile (sensitive to drops) |\n| Noise | Silent | Audible spinning/clicking |\n| Price | More expensive per GB | Cheaper per GB |\n| Lifespan | Limited write cycles | Can last decades |\n| Best for | OS, apps, games | Bulk storage, backups |\n\nRecommendation: Use an SSD for your OS and frequently used programs, HDD for large file storage."),
            ("How do I learn to code?",
             "This is an advice question about learning programming.",
             "Here's a roadmap to learn coding:\n\n1. **Pick a language**: Python (easiest), JavaScript (web), or Java (enterprise)\n2. **Free resources**:\n   - freeCodeCamp.org\n   - Codecademy\n   - The Odin Project (web dev)\n   - CS50 on edX (Harvard's intro course)\n3. **Practice daily**: Even 30 minutes counts\n4. **Build projects**: Start small (calculator, to-do list, weather app)\n5. **Read others' code**: GitHub is full of open source projects\n6. **Join communities**: Reddit r/learnprogramming, Discord servers\n7. **Don't memorize** - understand concepts and Google the rest\n\nThe most important thing: build stuff. Theory only goes so far."),
            ("What are you running on?",
             "The user is asking about my infrastructure. I know this from context.",
             "I'm running on your local hardware:\n- **Model**: Meta Llama 3.1 8B Instruct (GGUF Q4_K_M quantization)\n- **Backend**: llama-cpp-python with Vulkan (AMD GPU acceleration)\n- **GPU**: AMD Radeon (Vulkan compute)\n- **OS**: Windows 11\n- **Framework**: Sovereign Titan autonomous operating system\n\nEverything runs locally on your machine - no cloud dependency, full privacy."),
            ("I'm bored. What should I do?",
             "This is a conversational request for suggestions.",
             "Here are some ideas:\n\n**On your computer:**\n- Learn a new programming language\n- Start a coding project (build a game, website, or bot)\n- Watch a tech talk on YouTube\n- Explore a new game on Steam\n- Contribute to an open source project\n\n**Away from the screen:**\n- Go for a walk\n- Read a book\n- Cook something new\n- Exercise or stretch\n- Call a friend\n\nOr I can help you with something! Want me to search for a new game, find a tutorial, or start a project?"),
            ("What are environment variables?",
             "This is a technical knowledge question.",
             "Environment variables are key-value pairs stored in your operating system that configure how programs behave.\n\nExamples:\n- `PATH`: Directories where the OS looks for executables\n- `HOME`/`USERPROFILE`: Your home directory\n- `TEMP`: Temporary file directory\n\nUsed for:\n1. **Configuration**: Database URLs, API keys, feature flags\n2. **Security**: Store secrets outside your code\n3. **Portability**: Same code works in different environments\n\nSet them:\n- Windows: `$env:MY_VAR = 'value'` (PowerShell)\n- Linux/Mac: `export MY_VAR=value` (bash)\n- In code: `.env` files with python-dotenv"),
            ("Can you explain what an operating system does?",
             "This is an educational question about OS concepts.",
             "An operating system (OS) is software that manages your computer's hardware and provides services for applications.\n\nKey responsibilities:\n1. **Process management**: Running programs, multitasking, scheduling\n2. **Memory management**: Allocating RAM to programs\n3. **File system**: Organizing and accessing files on disk\n4. **Device drivers**: Communicating with hardware (GPU, keyboard, etc.)\n5. **User interface**: GUI (desktop) or CLI (terminal)\n6. **Security**: User accounts, permissions, protection\n7. **Networking**: Internet connectivity, protocols\n\nPopular OS: Windows (desktop), macOS (Apple), Linux (servers/dev), Android/iOS (mobile)."),
            ("What does 'the cloud' mean?",
             "This is a knowledge question about cloud computing.",
             "The cloud refers to servers and services accessed over the internet instead of on your local computer.\n\nTypes of cloud services:\n1. **IaaS** (Infrastructure): Virtual machines, storage (AWS EC2, Azure VMs)\n2. **PaaS** (Platform): App hosting without managing servers (Heroku, Google App Engine)\n3. **SaaS** (Software): Apps you use in browser (Gmail, Dropbox, Office 365)\n\nBenefits:\n- No hardware to maintain\n- Scale up or down instantly\n- Access from anywhere\n- Pay only for what you use\n\nMajor providers: AWS (Amazon), Azure (Microsoft), GCP (Google)."),
        ]

        return [self._make_direct_example(user_msg, thought, answer) for user_msg, thought, answer in items]

    # ------------------------------------------------------------------
    # Default tools description (used when no tool registry is wired)
    # ------------------------------------------------------------------

    @staticmethod
    def _default_tools_description() -> str:
        """Fallback tool descriptions matching the live ToolRegistry."""
        return """Available Tools:

1. system_control - Launch programs, kill processes, manage services
   Parameters: {"action": "start_program|kill_process|start_service|stop_service|restart_service", "target": "program or service name"}
   Common programs: chrome, msedge, firefox, notepad, calc, explorer, taskmgr, mspaint, snippingtool, code (VS Code), spotify, discord, steam, slack, winword, excel, powerpnt, obs64
   NOTE: Always use system_control to LAUNCH programs. Never use shell to open programs.

2. shell - Execute PowerShell commands
   Parameters: {"command": "the command to run"}

3. web_search - Search the internet
   Parameters: {"query": "search terms", "max_results": 5}

4. web_fetch - Fetch content from a URL
   Parameters: {"url": "https://example.com"}

5. file_read - Read file contents
   Parameters: {"path": "file path"}

6. file_write - Write content to a file
   Parameters: {"path": "file path", "content": "text content", "mode": "write|append"}

7. file_delete - Delete a file or directory
   Parameters: {"path": "file path", "recursive": false}

8. calculator - Evaluate math expressions
   Parameters: {"expression": "math expression"}

9. code_execute - Execute Python code
   Parameters: {"code": "python code"}

10. memory_search - Search conversation memory
    Parameters: {"query": "search terms", "collection": "conversations"}

11. system_map - Query system hardware and software
    Parameters: {"query_type": "summary|hardware|software|processes|network|displays|audio|usb|storage"}

12. audio_control - Control system audio
    Parameters: {"action": "set_volume|mute|unmute|speak|get_volume", "value": "volume level or text"}

13. software_control - Install, update, or remove software
    Parameters: {"action": "install|uninstall|update_all|search|check_updates", "package": "package name"}

14. screen_capture - Capture screenshots
    Parameters: {"region": "full|active_window|monitor_1|x,y,w,h"}

15. container_control - Manage Docker containers and WSL
    Parameters: {"action": "list|start|stop|restart|run|logs|prune|images|stats|wsl_list", "target": "container name", "command": "optional command"}"""
