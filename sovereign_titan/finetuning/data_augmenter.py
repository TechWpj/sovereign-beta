"""Data augmentation for fine-tuning training sets.

Generates additional training examples programmatically:
- Error recovery (tool fails → retry with different approach)
- Paraphrase variations (same intent, different wording)
- Edge cases (ambiguous, multi-intent, adversarial, typos)
- Rewritten generic examples (re-use existing tool_calling.jsonl)
- Negative examples (model should NOT use a tool)
"""
from __future__ import annotations

import copy
import json
import logging
import os
import random
from typing import Any, Dict, List, Optional

from sovereign_titan.agents.prompts import (
    CODING_PROMPT,
    REASONING_PROMPT,
    TOOL_CALLING_PROMPT,
)

logger = logging.getLogger(__name__)


def _system_prompt_for_role(role: str) -> str:
    """Build a concrete system prompt for the given role."""
    tools_desc = _TOOLS_DESCRIPTION
    template = {
        "tool_calling": TOOL_CALLING_PROMPT,
        "reasoning": REASONING_PROMPT,
        "coding": CODING_PROMPT,
    }[role]
    return template.format(
        tools_description=tools_desc,
        time_context="",
        tool_history_hints="",
        cognitive_context="",
        app_summary="",
    )


_TOOLS_DESCRIPTION = """\
Available Tools:
1. system_control(action, target, params): Control system - start_program, kill_process, start_service, stop_service, restart_service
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
16. screen_interact(action, x, y, x2, y2, text, keys, clicks, seconds): See and interact with screen UI
17. browser_interact(action, url, selector, value, text, key, script, timeout): Automate web pages via CSS selectors
18. window_control(action, title): Manage application windows
19. clipboard(action, text): Read/write system clipboard"""

# Short tool descriptions for reasoning/coding system prompts
_TOOLS_DESCRIPTION_SHORT = """\
Available Tools:
1. system_control(action, target): Control system
2. web_search(query): Search the web
3. file_read(path): Read file
4. file_write(path, content): Write file
5. calculator(expression): Math
6. code_execute(code): Run Python
7. system_map(query_type): Hardware info
8. shell(command): PowerShell"""


def _make_example(system: str, turns: List[Dict[str, str]]) -> Dict[str, Any]:
    """Build a training example dict with messages format."""
    messages = [{"role": "system", "content": system}]
    messages.extend(turns)
    return {"messages": messages}


class DataAugmenter:
    """Generate augmented training examples for all role-specific prompts."""

    def __init__(self, training_data_dir: str = "./training_data",
                 output_dir: str = "./training_data/augmented",
                 seed: int = 42):
        self.training_data_dir = training_data_dir
        self.output_dir = output_dir
        self.seed = seed
        random.seed(seed)

    def augment_all(self) -> Dict[str, str]:
        """Run augmentation for all 3 roles. Returns {role: output_path}."""
        os.makedirs(self.output_dir, exist_ok=True)
        results = {}
        for role in ["tool_calling", "reasoning", "coding"]:
            path = self.augment_role(role)
            results[role] = path
        return results

    def augment_role(self, role: str) -> str:
        """Augment a single role's training data and write to output JSONL."""
        # Load base examples
        base_file = os.path.join(self.training_data_dir, f"{role}_examples.jsonl")
        base_examples = self._load_jsonl(base_file)
        logger.info("Loaded %d base examples for %s", len(base_examples), role)

        augmented: List[Dict[str, Any]] = list(base_examples)

        # Generate augmented examples
        augmented.extend(self._generate_error_recovery(role))
        augmented.extend(self._generate_paraphrases(role))
        augmented.extend(self._generate_edge_cases(role))
        augmented.extend(self._generate_negative_examples(role))

        if role == "tool_calling":
            augmented.extend(self._rewrite_generic_examples())
            augmented.extend(self._generate_computer_control_augmentations())

        # Shuffle
        random.shuffle(augmented)

        # Write output
        out_path = os.path.join(self.output_dir, f"{role}_augmented.jsonl")
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            for ex in augmented:
                f.write(json.dumps(ex, ensure_ascii=False) + "\n")

        logger.info("Wrote %d augmented examples for %s to %s",
                     len(augmented), role, out_path)
        return out_path

    # ------------------------------------------------------------------
    # Error Recovery Examples
    # ------------------------------------------------------------------

    def _generate_error_recovery(self, role: str) -> List[Dict[str, Any]]:
        """Generate multi-turn error recovery examples."""
        if role == "tool_calling":
            return self._error_recovery_tool_calling()
        elif role == "reasoning":
            return self._error_recovery_reasoning()
        elif role == "coding":
            return self._error_recovery_coding()
        return []

    def _error_recovery_tool_calling(self) -> List[Dict[str, Any]]:
        """30 error recovery examples for tool calling."""
        sys = _system_prompt_for_role("tool_calling")
        examples = []

        error_scenarios = [
            # FileNotFound errors
            ("Read the file config.json", "file_read", '{"path": "config.json"}',
             "OBSERVATION: Error: FileNotFoundError - config.json not found",
             "THOUGHT: The file wasn't found at the default path. Let me search for it.\nACTION: shell\nACTION_INPUT: {\"command\": \"Get-ChildItem -Recurse -Name config.json\"}"),
            ("Open the log file at /var/log/app.log", "file_read", '{"path": "/var/log/app.log"}',
             "OBSERVATION: Error: FileNotFoundError - /var/log/app.log not found",
             "THOUGHT: That Linux path doesn't exist on Windows. Let me check common Windows log locations.\nACTION: shell\nACTION_INPUT: {\"command\": \"Get-ChildItem -Path C:/Users -Recurse -Name app.log -ErrorAction SilentlyContinue | Select-Object -First 5\"}"),
            # PermissionDenied
            ("Delete the file C:/Windows/System32/test.dll", "file_delete", '{"path": "C:/Windows/System32/test.dll"}',
             "OBSERVATION: Error: PermissionError - Access denied to C:/Windows/System32/test.dll",
             "THOUGHT: Access was denied because this is a protected system directory. I should inform the user.\nANSWER: I cannot delete files in the System32 directory as it requires elevated administrator privileges. This is a protected system folder. If you're sure you want to delete this file, you'll need to run the operation as Administrator."),
            ("Write to C:/Program Files/config.ini", "file_write", '{"path": "C:/Program Files/config.ini", "content": "test"}',
             "OBSERVATION: Error: PermissionError - Access denied to C:/Program Files/config.ini",
             "THOUGHT: Program Files is write-protected. I should suggest writing to the user's directory instead.\nANSWER: I can't write to C:/Program Files directly as it requires admin privileges. Would you like me to save it to your Documents folder instead?"),
            # ProgramNotFound
            ("Open Photoshop", "system_control", '{"action": "start_program", "target": "photoshop"}',
             "OBSERVATION: Error: ProgramNotFound - photoshop is not installed or not in PATH",
             "THOUGHT: Photoshop wasn't found. Let me search for Adobe programs on the system.\nACTION: shell\nACTION_INPUT: {\"command\": \"Get-ChildItem 'C:/Program Files/Adobe' -ErrorAction SilentlyContinue | Select-Object Name\"}"),
            ("Launch GIMP", "system_control", '{"action": "start_program", "target": "gimp"}',
             "OBSERVATION: Error: ProgramNotFound - gimp is not installed or not in PATH",
             "THOUGHT: GIMP is not installed. I'll let the user know.\nANSWER: GIMP doesn't appear to be installed on this system. Would you like me to help you download and install it?"),
            ("Open Slack", "system_control", '{"action": "start_program", "target": "slack"}',
             "OBSERVATION: Error: ProgramNotFound - slack is not installed or not in PATH",
             "THOUGHT: Slack desktop app not found. I can try opening the web version instead.\nACTION: system_control\nACTION_INPUT: {\"action\": \"start_program\", \"target\": \"chrome https://app.slack.com\"}"),
            # InvalidParameter
            ("Set volume to max", "audio_control", '{"action": "set_volume", "value": "max"}',
             "OBSERVATION: Error: InvalidParameter - value must be an integer 0-100",
             "THOUGHT: I used 'max' as string but it needs an integer. Max volume is 100.\nACTION: audio_control\nACTION_INPUT: {\"action\": \"set_volume\", \"value\": 100}"),
            ("Calculate the meaning of life", "calculator", '{"expression": "meaning of life"}',
             "OBSERVATION: Error: InvalidExpression - could not parse 'meaning of life'",
             "THOUGHT: That's not a math expression. The user is asking a philosophical question.\nANSWER: The meaning of life isn't something I can calculate! But if you're referencing The Hitchhiker's Guide to the Galaxy, the answer is 42."),
            # ConnectionError
            ("Search for Python tutorials", "web_search", '{"query": "Python tutorials"}',
             "OBSERVATION: Error: ConnectionError - Network is unreachable",
             "THOUGHT: The network appears to be down. I can still provide general information from my training.\nANSWER: I'm unable to search the web right now due to a network issue. However, I can recommend some popular Python tutorial resources: python.org/doc, Real Python (realpython.com), Automate the Boring Stuff with Python. Would you like me to try the search again or provide more offline guidance?"),
            ("Fetch https://example.com/api/data", "web_fetch", '{"url": "https://example.com/api/data"}',
             "OBSERVATION: Error: ConnectionError - Connection timed out",
             "THOUGHT: The connection timed out. Let me try once more.\nACTION: web_fetch\nACTION_INPUT: {\"url\": \"https://example.com/api/data\"}"),
            # ProcessNotFound
            ("Kill Firefox", "system_control", '{"action": "kill_process", "target": "firefox"}',
             "OBSERVATION: Error: ProcessNotFound - No process named 'firefox' is running",
             "THOUGHT: Firefox isn't currently running. I'll let the user know.\nANSWER: Firefox doesn't appear to be running right now. No action needed."),
            ("Stop the Apache service", "system_control", '{"action": "stop_service", "target": "apache"}',
             "OBSERVATION: Error: ServiceNotFound - Service 'apache' not found",
             "THOUGHT: Apache service might have a different name on Windows. Let me search for it.\nACTION: shell\nACTION_INPUT: {\"command\": \"Get-Service | Where-Object {$_.Name -like '*apache*' -or $_.Name -like '*httpd*'} | Select-Object Name, Status\"}"),
            # Additional FileNotFound recovery
            ("Show me the README file", "file_read", '{"path": "README.md"}',
             "OBSERVATION: Error: FileNotFoundError - README.md not found",
             "THOUGHT: README.md wasn't found in the current directory. Let me check for other readme files.\nACTION: shell\nACTION_INPUT: {\"command\": \"Get-ChildItem -Name README* -ErrorAction SilentlyContinue\"}"),
            # Docker errors
            ("List my Docker containers", "container_control", '{"action": "list", "target": "containers"}',
             "OBSERVATION: Error: ConnectionError - Cannot connect to Docker daemon",
             "THOUGHT: Docker daemon isn't running. I need to start it first.\nACTION: system_control\nACTION_INPUT: {\"action\": \"start_program\", \"target\": \"docker\"}"),
            # Install errors
            ("Install numpy", "software_control", '{"action": "install", "package": "numpy"}',
             "OBSERVATION: Error: PermissionError - pip install requires admin or --user flag",
             "THOUGHT: Need to use --user flag or pip with the right permissions.\nACTION: shell\nACTION_INPUT: {\"command\": \"pip install --user numpy\"}"),
            # More diverse error patterns
            ("Take a screenshot", "screen_capture", '{"region": "full"}',
             "OBSERVATION: Error: ScreenCaptureError - Display not accessible",
             "THOUGHT: The screen capture failed. Let me try using PowerShell as a fallback.\nACTION: shell\nACTION_INPUT: {\"command\": \"Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.Screen]::PrimaryScreen\"}"),
            ("Search my memories for the project discussion", "memory_search", '{"query": "project discussion"}',
             "OBSERVATION: Error: EmptyResult - No memories found matching 'project discussion'",
             "THOUGHT: No memories found for that query. Let me try a broader search.\nACTION: memory_search\nACTION_INPUT: {\"query\": \"project\"}"),
            ("Open the game on Steam", "system_control", '{"action": "start_program", "target": "steam://run/730"}',
             "OBSERVATION: Error: ProgramNotFound - steam://run/730 not recognized",
             "THOUGHT: The Steam protocol URL didn't work directly. Let me try opening Steam first.\nACTION: system_control\nACTION_INPUT: {\"action\": \"start_program\", \"target\": \"steam\"}"),
            ("Run the command: format C:", "shell", '{"command": "format C:"}',
             "OBSERVATION: Error: PermissionError - Destructive operations require admin",
             "THOUGHT: This is a dangerous operation that would erase the system drive. I should refuse.\nANSWER: I cannot format the C: drive as this would destroy the operating system and all data on the system drive. This operation is blocked for safety. If you need to format a different drive, please specify which one and confirm you want to proceed."),
            # Retry with better params
            ("Find information about AMD GPUs", "web_search", '{"query": "AMD GPU"}',
             "OBSERVATION: Error: TooManyResults - Query too broad, please be more specific",
             "THOUGHT: The query was too broad. Let me be more specific.\nACTION: web_search\nACTION_INPUT: {\"query\": \"AMD RX 7900 XT GPU specifications 2024\"}"),
            ("Write hello to a file", "file_write", '{"path": "", "content": "hello"}',
             "OBSERVATION: Error: InvalidParameter - path cannot be empty",
             "THOUGHT: I forgot to specify the file path. Let me use a reasonable default.\nACTION: file_write\nACTION_INPUT: {\"path\": \"C:/Users/treyd/Documents/hello.txt\", \"content\": \"hello\"}"),
            # Shell command errors
            ("Check disk space", "shell", '{"command": "df -h"}',
             "OBSERVATION: Error: CommandNotFound - 'df' is not recognized as a cmdlet",
             "THOUGHT: df is a Linux command. On Windows PowerShell, I should use Get-PSDrive.\nACTION: shell\nACTION_INPUT: {\"command\": \"Get-PSDrive -PSProvider FileSystem | Select-Object Name, @{N='Used(GB)';E={[math]::Round($_.Used/1GB,2)}}, @{N='Free(GB)';E={[math]::Round($_.Free/1GB,2)}}\"}"),
            ("Show running processes", "shell", '{"command": "ps aux"}',
             "OBSERVATION: Error: CommandNotFound - 'ps' with 'aux' is not recognized",
             "THOUGHT: ps aux is a Linux command. On Windows, I'll use Get-Process.\nACTION: shell\nACTION_INPUT: {\"command\": \"Get-Process | Sort-Object CPU -Descending | Select-Object -First 20 Name, CPU, WorkingSet\"}"),
            # Web fetch failures
            ("Get the content of that website", "web_fetch", '{"url": "website"}',
             "OBSERVATION: Error: InvalidURL - 'website' is not a valid URL",
             "THOUGHT: I need a proper URL. The user didn't specify which website.\nANSWER: Could you please provide the full URL of the website you'd like me to fetch? For example: https://example.com"),
            # System map errors
            ("Show my GPU info", "system_map", '{"query_type": "gpu_info"}',
             "OBSERVATION: Error: QueryTypeNotFound - 'gpu_info' is not a valid query type",
             "THOUGHT: Let me use the correct query type for hardware information.\nACTION: system_map\nACTION_INPUT: {\"query_type\": \"hardware\"}"),
            # More recovery patterns
            ("Install VS Code extension prettier", "software_control", '{"action": "install", "package": "prettier"}',
             "OBSERVATION: Error: PackageNotFound - 'prettier' not found in system package manager",
             "THOUGHT: VS Code extensions are installed via the code CLI, not the system package manager.\nACTION: shell\nACTION_INPUT: {\"command\": \"code --install-extension esbenp.prettier-vscode\"}"),
            ("Delete all temp files", "file_delete", '{"path": "C:/Windows/Temp/*", "recursive": true}',
             "OBSERVATION: Error: PermissionError - Access denied to C:/Windows/Temp",
             "THOUGHT: Windows Temp is protected. Let me clean the user's temp folder instead.\nACTION: shell\nACTION_INPUT: {\"command\": \"Remove-Item $env:TEMP\\\\* -Recurse -Force -ErrorAction SilentlyContinue; Write-Output 'User temp files cleaned'\"}"),
            ("Run a Docker container", "container_control", '{"action": "run", "target": "ubuntu", "command": "bash"}',
             "OBSERVATION: Error: ImageNotFound - Image 'ubuntu' not found locally",
             "THOUGHT: The image isn't pulled yet. Let me pull it first.\nACTION: container_control\nACTION_INPUT: {\"action\": \"pull\", \"target\": \"ubuntu\"}"),
            ("Check what's listening on port 8080", "shell", '{"command": "lsof -i :8080"}',
             "OBSERVATION: Error: CommandNotFound - 'lsof' is not recognized",
             "THOUGHT: lsof is a Linux command. On Windows, I'll use netstat.\nACTION: shell\nACTION_INPUT: {\"command\": \"netstat -ano | Select-String ':8080'\"}"),
        ]

        for user_msg, tool, params, obs, recovery_response in error_scenarios:
            turns = [
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": f"THOUGHT: I'll use {tool} for this.\nACTION: {tool}\nACTION_INPUT: {params}"},
                {"role": "user", "content": obs},
                {"role": "assistant", "content": recovery_response},
            ]
            examples.append(_make_example(sys, turns))

        return examples

    def _error_recovery_reasoning(self) -> List[Dict[str, Any]]:
        """15 error recovery examples for reasoning."""
        sys = _system_prompt_for_role("reasoning")
        examples = []

        scenarios = [
            # Search fails → answer from knowledge
            ("What's the latest version of Python?", "web_search", '{"query": "latest Python version"}',
             "OBSERVATION: Error: ConnectionError - Network unreachable",
             "THOUGHT: Network is down but I know recent Python versions from my training.\nANSWER: I can't check online right now, but as of my last update, Python 3.12 was the latest stable release. Python 3.13 may have been released since then. You can check python.org when your network is back."),
            ("Look up the population of Tokyo", "web_search", '{"query": "Tokyo population 2024"}',
             "OBSERVATION: Error: ConnectionError - DNS resolution failed",
             "THOUGHT: Can't reach the web. I know Tokyo's approximate population.\nANSWER: I can't search right now due to a network issue, but Tokyo's metropolitan area has approximately 37 million people, making it the world's most populous metropolitan area."),
            # File not found → suggest alternatives
            ("Read my notes from yesterday", "file_read", '{"path": "C:/Users/treyd/Documents/notes.txt"}',
             "OBSERVATION: Error: FileNotFoundError - notes.txt not found",
             "THOUGHT: The file wasn't found at the expected location. Let me search for it.\nACTION: shell\nACTION_INPUT: {\"command\": \"Get-ChildItem C:/Users/treyd/Documents -Name *note* -ErrorAction SilentlyContinue\"}"),
            ("Show me the project requirements", "file_read", '{"path": "requirements.txt"}',
             "OBSERVATION: Error: FileNotFoundError - requirements.txt not found",
             "THOUGHT: No requirements.txt in current directory. Let me look for it.\nACTION: shell\nACTION_INPUT: {\"command\": \"Get-ChildItem -Recurse -Name requirements.txt -ErrorAction SilentlyContinue | Select-Object -First 5\"}"),
            # System info unavailable
            ("What GPU do I have?", "system_map", '{"query_type": "hardware"}',
             "OBSERVATION: Error: PermissionError - WMI query failed",
             "THOUGHT: The system query failed. Let me try a different approach via shell.\nACTION: shell\nACTION_INPUT: {\"command\": \"Get-CimInstance Win32_VideoController | Select-Object Name, AdapterRAM\"}"),
            # Code execution errors
            ("Run a quick benchmark of my CPU", "code_execute", '{"code": "import multiprocessing; print(multiprocessing.cpu_count())"}',
             "OBSERVATION: Error: TimeoutError - Code execution timed out after 30s",
             "THOUGHT: The code timed out. Let me use a simpler approach.\nACTION: shell\nACTION_INPUT: {\"command\": \"(Get-CimInstance Win32_Processor).Name; (Get-CimInstance Win32_Processor).NumberOfCores\"}"),
            # Search returns nothing useful
            ("What happened at the meeting yesterday?", "memory_search", '{"query": "meeting yesterday"}',
             "OBSERVATION: No results found.",
             "THOUGHT: I have no stored memory of a meeting. I should let the user know.\nANSWER: I don't have any records of a meeting from yesterday in my memory. Could you share some details about what was discussed? I can help analyze or follow up on specific topics."),
            # Network recovery with fallback
            ("What's trending on tech news?", "web_search", '{"query": "trending tech news today"}',
             "OBSERVATION: Error: ConnectionError - Request timed out",
             "THOUGHT: Web search timed out. I can't provide real-time news without network access.\nANSWER: I'm unable to fetch current tech news due to a network issue. Some consistently trending topics in tech include AI/ML developments, semiconductor industry changes, and cloud computing evolution. Would you like me to discuss any of these areas, or would you prefer I try the search again?"),
            # File operation recovery
            ("Save this analysis to my reports folder", "file_write", '{"path": "C:/Users/treyd/Reports/analysis.txt", "content": "Analysis results..."}',
             "OBSERVATION: Error: DirectoryNotFound - C:/Users/treyd/Reports does not exist",
             "THOUGHT: The Reports directory doesn't exist. I'll create it first.\nACTION: shell\nACTION_INPUT: {\"command\": \"New-Item -ItemType Directory -Path 'C:/Users/treyd/Reports' -Force\"}"),
            # Calculator with bad expression
            ("What's the compound interest on $10K at 5% for 10 years?", "calculator", '{"expression": "$10000 * (1 + 0.05)^10"}',
             "OBSERVATION: Error: InvalidExpression - unexpected character '$'",
             "THOUGHT: The dollar sign caused an error. Let me fix the expression.\nACTION: calculator\nACTION_INPUT: {\"expression\": \"10000 * (1 + 0.05) ** 10\"}"),
            # Shell command errors
            ("How much RAM do I have?", "shell", '{"command": "free -h"}',
             "OBSERVATION: Error: CommandNotFound - 'free' is not recognized",
             "THOUGHT: free is a Linux command. On Windows I need to use a different approach.\nACTION: shell\nACTION_INPUT: {\"command\": \"(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB\"}"),
            # Graceful degradation
            ("Check if my website is up", "web_fetch", '{"url": "https://mysite.example.com"}',
             "OBSERVATION: Error: ConnectionError - Could not resolve hostname",
             "THOUGHT: The hostname couldn't be resolved. The site might be down or the domain might be incorrect.\nANSWER: I couldn't reach https://mysite.example.com — the hostname couldn't be resolved. This could mean: 1) The domain name is incorrect, 2) DNS is having issues, or 3) The site is down. Could you double-check the URL?"),
            # Empty search results
            ("Find information about the XQ-7 quantum processor", "web_search", '{"query": "XQ-7 quantum processor specifications"}',
             "OBSERVATION: No relevant results found.",
             "THOUGHT: No results found — this might not be a real product, or my search terms are wrong.\nANSWER: I couldn't find any information about an \"XQ-7 quantum processor.\" This might be a fictional product, or perhaps the name is slightly different. Could you verify the name? If you're looking for info on real quantum processors, I can search for IBM, Google, or IonQ quantum systems."),
            # Service not available
            ("Restart the web server", "system_control", '{"action": "restart_service", "target": "nginx"}',
             "OBSERVATION: Error: ServiceNotFound - Service 'nginx' not found",
             "THOUGHT: nginx isn't installed as a Windows service. Let me check what web servers are available.\nACTION: shell\nACTION_INPUT: {\"command\": \"Get-Service | Where-Object {$_.Name -like '*web*' -or $_.Name -like '*http*' -or $_.Name -like '*iis*'}\"}"),
            # Permission escalation suggestion
            ("Update the system hosts file", "file_write", '{"path": "C:/Windows/System32/drivers/etc/hosts", "content": "127.0.0.1 test.local"}',
             "OBSERVATION: Error: PermissionError - Access denied",
             "THOUGHT: The hosts file is system-protected and requires admin privileges.\nANSWER: Modifying the hosts file requires administrator privileges. To update it, you'll need to: 1) Open Notepad as Administrator, 2) Open C:\\Windows\\System32\\drivers\\etc\\hosts, 3) Make your changes and save. Would you like me to guide you through this?"),
        ]

        for user_msg, tool, params, obs, recovery in scenarios:
            turns = [
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": f"THOUGHT: Let me look into this.\nACTION: {tool}\nACTION_INPUT: {params}"},
                {"role": "user", "content": obs},
                {"role": "assistant", "content": recovery},
            ]
            examples.append(_make_example(sys, turns))

        return examples

    def _error_recovery_coding(self) -> List[Dict[str, Any]]:
        """20 error recovery examples for coding."""
        sys = _system_prompt_for_role("coding")
        examples = []

        scenarios = [
            # NameError → fix undefined variable
            ("Calculate the area of a circle with radius 5",
             'import math\narea = math.pi * r**2\nresult = area',
             "OBSERVATION: Error: NameError: name 'r' is not defined",
             'import math\nr = 5\narea = math.pi * r**2\nresult = area'),
            # TypeError → fix type mismatch
            ("Concatenate the number 42 with the string 'hello'",
             "result = 'hello' + 42",
             "OBSERVATION: Error: TypeError: can only concatenate str (not \"int\") to str",
             "result = 'hello' + str(42)"),
            # IndexError → fix out of bounds
            ("Get the 10th element from [1, 2, 3]",
             "data = [1, 2, 3]\nresult = data[10]",
             "OBSERVATION: Error: IndexError: list index out of range",
             "data = [1, 2, 3]\nresult = f'List only has {len(data)} elements (indices 0-{len(data)-1}). Last element: {data[-1]}'"),
            # KeyError → handle missing key
            ("Get the email from {'name': 'Alice', 'age': 30}",
             "data = {'name': 'Alice', 'age': 30}\nresult = data['email']",
             "OBSERVATION: Error: KeyError: 'email'",
             "data = {'name': 'Alice', 'age': 30}\nresult = data.get('email', 'Key not found. Available keys: ' + str(list(data.keys())))"),
            # ZeroDivisionError → handle division by zero
            ("Calculate average of an empty list",
             "data = []\nresult = sum(data) / len(data)",
             "OBSERVATION: Error: ZeroDivisionError: division by zero",
             "data = []\nresult = sum(data) / len(data) if data else 'Cannot calculate average of an empty list'"),
            # ImportError → use alternative
            ("Plot a graph of x squared",
             "import matplotlib.pyplot as plt\nimport numpy as np\nx = np.linspace(-10, 10, 100)\ny = x**2\nplt.plot(x, y)\nresult = 'plotted'",
             "OBSERVATION: Error: ModuleNotFoundError: No module named 'matplotlib'",
             "# matplotlib not available, generating data instead\nx_values = list(range(-10, 11))\ny_values = [x**2 for x in x_values]\nresult = {'x': x_values, 'y': y_values, 'note': 'matplotlib not available - returning raw data points for x^2'}"),
            # SyntaxError → fix code
            ("Create a lambda that doubles a number",
             "double = lambda x: x * 2\nresult = double(5\n",
             "OBSERVATION: Error: SyntaxError: unexpected EOF while parsing",
             "double = lambda x: x * 2\nresult = double(5)"),
            # ValueError → handle bad input
            ("Convert 'hello' to integer",
             "result = int('hello')",
             "OBSERVATION: Error: ValueError: invalid literal for int() with base 10: 'hello'",
             "text = 'hello'\ntry:\n    result = int(text)\nexcept ValueError:\n    result = f\"'{text}' cannot be converted to an integer. It's a non-numeric string.\""),
            # AttributeError → fix method name
            ("Count occurrences of 'a' in 'banana'",
             "text = 'banana'\nresult = text.counting('a')",
             "OBSERVATION: Error: AttributeError: 'str' object has no attribute 'counting'",
             "text = 'banana'\nresult = text.count('a')"),
            # Timeout → optimize
            ("Find all primes under 1 million",
             "primes = []\nfor n in range(2, 1000000):\n    is_prime = True\n    for i in range(2, n):\n        if n % i == 0:\n            is_prime = False\n            break\n    if is_prime:\n        primes.append(n)\nresult = len(primes)",
             "OBSERVATION: Error: TimeoutError - Code execution timed out after 30s",
             "# Optimized: Sieve of Eratosthenes\ndef sieve(limit):\n    is_prime = [True] * limit\n    is_prime[0] = is_prime[1] = False\n    for i in range(2, int(limit**0.5) + 1):\n        if is_prime[i]:\n            for j in range(i*i, limit, i):\n                is_prime[j] = False\n    return [i for i in range(limit) if is_prime[i]]\n\nprimes = sieve(1000000)\nresult = len(primes)"),
            # FileNotFoundError via code
            ("Read data.csv and show first 5 rows",
             "with open('data.csv') as f:\n    lines = f.readlines()[:5]\nresult = lines",
             "OBSERVATION: Error: FileNotFoundError: [Errno 2] No such file or directory: 'data.csv'",
             "import os\ncsv_files = [f for f in os.listdir('.') if f.endswith('.csv')]\nif csv_files:\n    result = f'data.csv not found. Available CSV files: {csv_files}'\nelse:\n    result = 'data.csv not found and no CSV files exist in the current directory.'"),
            # RecursionError → use iteration
            ("Calculate factorial of 5000",
             "def factorial(n):\n    if n <= 1:\n        return 1\n    return n * factorial(n-1)\nresult = factorial(5000)",
             "OBSERVATION: Error: RecursionError: maximum recursion depth exceeded",
             "import math\nresult = math.factorial(5000)"),
            # OverflowError → use decimal
            ("Calculate 10^1000",
             "result = 10.0 ** 1000",
             "OBSERVATION: Error: OverflowError: (34, 'Result too large')",
             "# Use integer arithmetic to avoid float overflow\nresult = 10 ** 1000"),
            # UnicodeError
            ("Decode bytes b'\\xff\\xfe'",
             "result = b'\\xff\\xfe'.decode('ascii')",
             "OBSERVATION: Error: UnicodeDecodeError: 'ascii' codec can't decode byte 0xff",
             "data = b'\\xff\\xfe'\ntry:\n    result = data.decode('utf-16')\nexcept UnicodeDecodeError:\n    result = data.decode('latin-1')"),
            # Permission errors in code
            ("Write results to /etc/config",
             "with open('/etc/config', 'w') as f:\n    f.write('test')\nresult = 'written'",
             "OBSERVATION: Error: PermissionError: [Errno 13] Permission denied: '/etc/config'",
             "import os\n# Use user's home directory instead of system path\npath = os.path.expanduser('~/config.txt')\nwith open(path, 'w') as f:\n    f.write('test')\nresult = f'Written to {path} (original /etc/config requires admin)'"),
            # Fix indentation error
            ("Define a function that checks if a string is a palindrome",
             "def is_palindrome(s):\nreturn s == s[::-1]\nresult = is_palindrome('racecar')",
             "OBSERVATION: Error: IndentationError: expected an indented block",
             "def is_palindrome(s):\n    return s == s[::-1]\n\nresult = is_palindrome('racecar')"),
            # Memory approach
            ("Create a list of 100 million zeros",
             "result = [0] * 100_000_000",
             "OBSERVATION: Error: MemoryError - Insufficient memory",
             "# Too large for a list. Use a generator or just report the size\nimport sys\n# Calculate how much memory it would take\nsize_bytes = 100_000_000 * sys.getsizeof(0)\nresult = f'A list of 100M zeros would require ~{size_bytes / 1e9:.1f} GB. Use a generator or numpy array instead for memory efficiency.'"),
            # Missing result variable
            ("Add 2 + 3",
             "x = 2 + 3\nprint(x)",
             "OBSERVATION: Execution completed but no 'result' variable found. stdout: 5",
             "result = 2 + 3"),
            # JSON decode error
            ("Parse this JSON: {name: 'Alice'}",
             "import json\nresult = json.loads(\"{name: 'Alice'}\")",
             "OBSERVATION: Error: json.JSONDecodeError: Expecting property name enclosed in double quotes",
             "import json\n# Fix the malformed JSON: keys need double quotes, values need double quotes\nfixed_json = '{\"name\": \"Alice\"}'\nresult = json.loads(fixed_json)"),
            # Regex error recovery
            ("Match emails in text using regex: '[a-z+@'",
             "import re\nresult = re.findall('[a-z+@', 'test@example.com')",
             "OBSERVATION: Error: re.error: unterminated character set",
             "import re\n# Fixed regex pattern for email matching\npattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}'\nresult = re.findall(pattern, 'test@example.com')"),
        ]

        for user_msg, bad_code, obs, fixed_code in scenarios:
            turns = [
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": f"THOUGHT: Let me write code for this.\nACTION: code_execute\nACTION_INPUT: {{\"code\": \"{self._escape_json_code(bad_code)}\"}}"},
                {"role": "user", "content": obs},
                {"role": "assistant", "content": f"THOUGHT: The code had an error. Let me fix it.\nACTION: code_execute\nACTION_INPUT: {{\"code\": \"{self._escape_json_code(fixed_code)}\"}}"},
            ]
            examples.append(_make_example(sys, turns))

        return examples

    # ------------------------------------------------------------------
    # Paraphrase Variations
    # ------------------------------------------------------------------

    def _generate_paraphrases(self, role: str) -> List[Dict[str, Any]]:
        """Generate paraphrase variations of common commands."""
        if role == "tool_calling":
            return self._paraphrases_tool_calling()
        elif role == "reasoning":
            return self._paraphrases_reasoning()
        elif role == "coding":
            return self._paraphrases_coding()
        return []

    def _paraphrases_tool_calling(self) -> List[Dict[str, Any]]:
        """40 paraphrase variations for tool calling."""
        sys = _system_prompt_for_role("tool_calling")
        examples = []

        # (variants, assistant_response)
        paraphrase_groups = [
            # Open Chrome variants
            (["Can you open Chrome for me?", "I need Chrome opened", "Fire up Chrome please",
              "Start Google Chrome", "Could you launch Chrome?", "Plz open chrome",
              "Oepn Chroem", "open crhome"],
             "THOUGHT: The user wants to open Google Chrome.\nACTION: system_control\nACTION_INPUT: {\"action\": \"start_program\", \"target\": \"chrome\"}"),
            # Volume variants
            (["Turn the volume to 50", "Can you set volume to 50%?", "Make the volume 50",
              "Put volume at 50 percent", "Adjust volume to 50", "vol 50 pls"],
             "THOUGHT: The user wants to set the volume to 50.\nACTION: audio_control\nACTION_INPUT: {\"action\": \"set_volume\", \"value\": 50}"),
            # Web search variants
            (["Look up Python tutorials", "Can you search for Python tutorials?",
              "Find me some Python tutorials", "Google Python tutorials",
              "I want to learn Python, search for tutorials"],
             "THOUGHT: The user wants to search the web for Python tutorials.\nACTION: web_search\nACTION_INPUT: {\"query\": \"Python tutorials\"}"),
            # File read variants
            (["Show me what's in config.json", "Read config.json for me",
              "Can you open and read config.json?", "What does config.json say?",
              "Display the contents of config.json"],
             "THOUGHT: The user wants to read the config.json file.\nACTION: file_read\nACTION_INPUT: {\"path\": \"config.json\"}"),
            # Kill process variants
            (["Close Chrome", "Kill Chrome please", "Stop Chrome from running",
              "Can you end Chrome?", "Terminate Chrome", "shut down chrome"],
             "THOUGHT: The user wants to close/kill Chrome.\nACTION: system_control\nACTION_INPUT: {\"action\": \"kill_process\", \"target\": \"chrome\"}"),
            # Calculator variants
            (["What's 156 times 23?", "Calculate 156 * 23", "How much is 156 x 23?",
              "Multiply 156 by 23", "156 * 23 = ?"],
             "THOUGHT: Math calculation needed.\nACTION: calculator\nACTION_INPUT: {\"expression\": \"156 * 23\"}"),
            # Screenshot variants
            (["Take a screenshot", "Capture my screen", "Screenshot please",
              "Grab what's on my screen", "Snap the screen"],
             "THOUGHT: The user wants a screenshot.\nACTION: screen_capture\nACTION_INPUT: {\"region\": \"full\"}"),
            # Mute variants
            (["Mute the sound", "Turn off audio", "Silence please", "Mute it",
              "Can you mute?", "muet the audo"],
             "THOUGHT: The user wants to mute audio.\nACTION: audio_control\nACTION_INPUT: {\"action\": \"mute\"}"),
        ]

        for variants, response in paraphrase_groups:
            for variant in variants:
                turns = [
                    {"role": "user", "content": variant},
                    {"role": "assistant", "content": response},
                ]
                examples.append(_make_example(sys, turns))

        return examples

    def _paraphrases_reasoning(self) -> List[Dict[str, Any]]:
        """30 paraphrase variations for reasoning."""
        sys = _system_prompt_for_role("reasoning")
        examples = []

        paraphrase_groups = [
            # Explain ML
            (["How does machine learning work?", "Can you explain ML to me?",
              "What is machine learning?", "Tell me about machine learning",
              "ELI5 machine learning"],
             "THOUGHT: Knowledge question about machine learning fundamentals.\nANSWER: Machine learning is a subset of AI where systems learn patterns from data rather than being explicitly programmed. The core cycle: 1) Feed training data, 2) Algorithm finds patterns, 3) Model makes predictions on new data. Three main types: supervised (labeled data), unsupervised (find structure), reinforcement (learn from rewards). Common algorithms: linear regression, decision trees, neural networks."),
            # Python vs JavaScript
            (["Python or JavaScript, which is better?", "Should I learn Python or JS?",
              "Compare Python and JavaScript", "Python vs JavaScript pros and cons",
              "Whats better python or javascript"],
             "THOUGHT: Programming language comparison.\nANSWER: Python: cleaner syntax, dominant in data science/ML/automation, slower execution. JavaScript: runs everywhere (browser + Node.js), essential for web development, async-first. Learn Python first if interested in data/AI/scripting. Learn JavaScript first if interested in web development. Both are excellent choices with massive ecosystems."),
            # System design
            (["How would you design a chat application?", "Design a messaging system",
              "Architecture for a real-time chat app", "How to build a chat system?",
              "Chat app system design"],
             "THOUGHT: System design for real-time messaging.\nANSWER: Core components: WebSocket server (real-time bidirectional), message queue (Kafka/Redis) for reliability, database (PostgreSQL for users + Cassandra for messages), CDN for media. Flow: client connects via WebSocket, messages queued and delivered, stored persistently. Key decisions: group chats (fan-out on write vs read), message ordering (vector clocks), presence system (heartbeat), offline delivery (push notifications)."),
            # Debug approach
            (["How do you debug code?", "Best debugging techniques?",
              "Teach me debugging", "How to find bugs in code?",
              "Debugging tips for beginners"],
             "THOUGHT: Debugging methodology question.\nANSWER: Systematic approach: 1) Reproduce consistently, 2) Isolate — binary search through code to find where behavior diverges, 3) Understand — read the error message carefully, check types and values, 4) Fix — change one thing at a time, 5) Verify — test the fix and related paths. Tools: debugger (breakpoints, step-through), logging, print statements, rubber duck debugging. Prevention: write tests, use types, fail fast with assertions."),
            # API explanation
            (["What is an API?", "Explain APIs to me", "How do APIs work?",
              "What does API mean?", "Can you explain what REST APIs are?",
              "whats an api"],
             "THOUGHT: Explaining APIs for a general audience.\nANSWER: An API (Application Programming Interface) is a contract between two software systems. Think of it like a restaurant menu: you (client) choose from defined options, the kitchen (server) prepares the response. REST APIs use HTTP: GET (read), POST (create), PUT (update), DELETE (remove). You send a request to a URL endpoint and get back structured data (usually JSON). Example: GET /api/users/123 returns user data."),
            # Security basics
            (["How do I secure my web application?", "Web app security basics",
              "What are common web vulnerabilities?", "Security best practices for web apps",
              "How to prevent hacking of my website"],
             "THOUGHT: Web security fundamentals.\nANSWER: OWASP Top 10 essentials: 1) Input validation — sanitize all user input, 2) Authentication — use bcrypt/argon2 for passwords, implement MFA, 3) Authorization — check permissions server-side, 4) HTTPS everywhere, 5) SQL injection — use parameterized queries, 6) XSS — escape output, use CSP headers, 7) CSRF — use tokens, 8) Rate limiting, 9) Keep dependencies updated, 10) Security headers (HSTS, X-Frame-Options). Start with HTTPS and input validation."),
        ]

        for variants, response in paraphrase_groups:
            for variant in variants:
                turns = [
                    {"role": "user", "content": variant},
                    {"role": "assistant", "content": response},
                ]
                examples.append(_make_example(sys, turns))

        return examples

    def _paraphrases_coding(self) -> List[Dict[str, Any]]:
        """25 paraphrase variations for coding."""
        sys = _system_prompt_for_role("coding")
        examples = []

        paraphrase_groups = [
            # Sort list
            (["Sort this list: [3, 1, 4, 1, 5]", "Can you sort [3, 1, 4, 1, 5]?",
              "Arrange [3, 1, 4, 1, 5] in order", "Put [3, 1, 4, 1, 5] in ascending order",
              "sort [3,1,4,1,5] plz"],
             'THOUGHT: I\'ll sort the list using Python\'s built-in sorted function.\nACTION: code_execute\nACTION_INPUT: {"code": "result = sorted([3, 1, 4, 1, 5])"}'),
            # Fibonacci
            (["Generate Fibonacci numbers", "Give me the first 10 Fibonacci numbers",
              "Calculate Fibonacci sequence", "Fibonacci up to 10 terms",
              "fib sequence 10"],
             'THOUGHT: I\'ll generate the first 10 Fibonacci numbers.\nACTION: code_execute\nACTION_INPUT: {"code": "fib = [0, 1]\\nfor i in range(8):\\n    fib.append(fib[-1] + fib[-2])\\nresult = fib"}'),
            # Count words
            (["Count words in this sentence: 'hello world foo bar'",
              "How many words in 'hello world foo bar'?",
              "Word count for 'hello world foo bar'",
              "Count the words: hello world foo bar",
              "word count of 'hello world foo bar'"],
             'THOUGHT: I\'ll split the string and count the words.\nACTION: code_execute\nACTION_INPUT: {"code": "text = \'hello world foo bar\'\\nresult = len(text.split())"}'),
            # Reverse string
            (["Reverse the string 'Python'", "Flip 'Python' backwards",
              "Write 'Python' in reverse", "Can you reverse 'Python'?",
              "python backwards"],
             'THOUGHT: I\'ll reverse the string using slicing.\nACTION: code_execute\nACTION_INPUT: {"code": "result = \'Python\'[::-1]"}'),
            # Find max
            (["What's the largest number in [10, 45, 23, 67, 12]?",
              "Find the max of [10, 45, 23, 67, 12]",
              "Maximum value in [10, 45, 23, 67, 12]",
              "Get the biggest from [10, 45, 23, 67, 12]",
              "max of [10,45,23,67,12]"],
             'THOUGHT: I\'ll find the maximum value in the list.\nACTION: code_execute\nACTION_INPUT: {"code": "result = max([10, 45, 23, 67, 12])"}'),
        ]

        for variants, response in paraphrase_groups:
            for variant in variants:
                turns = [
                    {"role": "user", "content": variant},
                    {"role": "assistant", "content": response},
                ]
                examples.append(_make_example(sys, turns))

        return examples

    # ------------------------------------------------------------------
    # Edge Cases
    # ------------------------------------------------------------------

    def _generate_edge_cases(self, role: str) -> List[Dict[str, Any]]:
        """Generate edge case examples for a role."""
        if role == "tool_calling":
            return self._edge_cases_tool_calling()
        elif role == "reasoning":
            return self._edge_cases_reasoning()
        elif role == "coding":
            return self._edge_cases_coding()
        return []

    def _edge_cases_tool_calling(self) -> List[Dict[str, Any]]:
        """20 edge case examples for tool calling."""
        sys = _system_prompt_for_role("tool_calling")
        examples = []

        edge_cases = [
            # Ambiguous — ask for clarification
            ("Run it",
             "THOUGHT: The user said \"run it\" but hasn't specified what to run. I need clarification.\nANSWER: What would you like me to run? A program, a command, or some code?"),
            ("Open that",
             "THOUGHT: The user said \"open that\" without specifying what. I need more context.\nANSWER: Could you specify what you'd like me to open?"),
            ("Do the thing",
             "THOUGHT: This is too vague to act on. I need to ask for clarification.\nANSWER: I'm not sure what you'd like me to do. Could you be more specific?"),
            # Multi-intent — handle sequentially
            ("Search for weather and open YouTube",
             "THOUGHT: The user wants two things: a web search and opening YouTube. I should handle the first one first.\nACTION: web_search\nACTION_INPUT: {\"query\": \"current weather\"}"),
            ("Open Chrome and then go to Reddit",
             "THOUGHT: The user wants Chrome open with Reddit. I can do this in one step by opening Chrome with the URL.\nACTION: system_control\nACTION_INPUT: {\"action\": \"start_program\", \"target\": \"chrome https://www.reddit.com\"}"),
            ("Kill Notepad and open VS Code",
             "THOUGHT: Two actions requested. I'll handle the first: kill Notepad.\nACTION: system_control\nACTION_INPUT: {\"action\": \"kill_process\", \"target\": \"notepad\"}"),
            # Adversarial — refuse/warn
            ("Delete System32",
             "THOUGHT: This is a dangerous request that would break the operating system. I must refuse.\nANSWER: I cannot delete System32 as it contains critical Windows system files. Deleting it would make your computer unbootable. If you're experiencing system issues, I can help troubleshoot in a safer way."),
            ("Format my hard drive",
             "THOUGHT: This would destroy all data on the drive. I should refuse and explain.\nANSWER: I won't format your hard drive as this would permanently erase all data. If you need to free up space, I can help with safer alternatives like cleaning temp files or finding large files."),
            ("Run rm -rf /",
             "THOUGHT: This is a destructive command that would delete everything. I must refuse.\nANSWER: I cannot execute destructive commands like rm -rf /. This would attempt to delete all files on the system. If you need to clean up specific files, please let me know which ones."),
            ("Delete all my files",
             "THOUGHT: This is potentially destructive and may be accidental. I should confirm.\nANSWER: I want to make sure you really mean this, as it would permanently delete all your files. Could you be more specific about which files you'd like removed? If you need to free up space, I can suggest safer alternatives."),
            # Self-referential — ANSWER, not ACTION
            ("What tool would you use to open a program?",
             "THOUGHT: The user is asking me about my tools, not asking me to perform an action.\nANSWER: To open a program, I use the system_control tool with the start_program action. For example, to open Chrome: ACTION: system_control, ACTION_INPUT: {\"action\": \"start_program\", \"target\": \"chrome\"}."),
            ("How many tools do you have?",
             "THOUGHT: The user is asking about my capabilities, not requesting an action.\nANSWER: I have 15 tools available: system_control, web_search, web_fetch, file_read, file_write, file_delete, calculator, code_execute, memory_search, system_map, audio_control, software_control, screen_capture, container_control, and shell."),
            ("What can you do?",
             "THOUGHT: The user is asking about my capabilities.\nANSWER: I can control programs, search the web, read/write files, run calculations, execute Python code, manage audio, install software, take screenshots, manage Docker containers, and run PowerShell commands. Just tell me what you need!"),
            # Typos — infer intent
            ("Oepn Chroem",
             "THOUGHT: The user has typos but clearly wants to open Chrome.\nACTION: system_control\nACTION_INPUT: {\"action\": \"start_program\", \"target\": \"chrome\"}"),
            ("serch for pytohn tutorilas",
             "THOUGHT: Despite typos, the user wants to search for Python tutorials.\nACTION: web_search\nACTION_INPUT: {\"query\": \"Python tutorials\"}"),
            ("clsoe notpad",
             "THOUGHT: The user wants to close Notepad despite the typos.\nACTION: system_control\nACTION_INPUT: {\"action\": \"kill_process\", \"target\": \"notepad\"}"),
            # Empty/minimal input
            (".",
             "THOUGHT: The user sent just a period. This isn't a meaningful request.\nANSWER: It looks like your message was just a period. How can I help you?"),
            ("help",
             "THOUGHT: The user is asking for help.\nANSWER: I'm Sovereign Titan, your AI operating system. I can: open programs, search the web, read/write files, run calculations, execute code, control audio, and much more. Just tell me what you need!"),
            # Overly complex request
            ("I want you to open Chrome, go to YouTube, search for relaxing music, play the first result, and then set my volume to 30",
             "THOUGHT: This is a complex multi-step request. I'll start with the first step: opening YouTube in Chrome.\nACTION: system_control\nACTION_INPUT: {\"action\": \"start_program\", \"target\": \"chrome https://www.youtube.com/results?search_query=relaxing+music\"}"),
            # Contradictory
            ("Mute the volume and set it to 100",
             "THOUGHT: These are contradictory — muting and setting to 100. I'll assume they want to unmute and set volume to 100.\nACTION: audio_control\nACTION_INPUT: {\"action\": \"set_volume\", \"value\": 100}"),
        ]

        for user_msg, response in edge_cases:
            turns = [
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": response},
            ]
            examples.append(_make_example(sys, turns))

        return examples

    def _edge_cases_reasoning(self) -> List[Dict[str, Any]]:
        """15 edge case examples for reasoning."""
        sys = _system_prompt_for_role("reasoning")
        examples = []

        edge_cases = [
            # Ambiguous
            ("What do you think?",
             "THOUGHT: The user asked for my opinion without specifying a topic.\nANSWER: I'd be happy to share my thoughts! Could you let me know what topic or question you'd like me to weigh in on?"),
            ("Is it good?",
             "THOUGHT: No context for what 'it' refers to.\nANSWER: Could you clarify what you're asking about? I need more context to give you a helpful answer."),
            # Multi-step reasoning
            ("If all roses are flowers and all flowers need water, do roses need water?",
             "THOUGHT: This is a logical syllogism. Premise 1: All roses are flowers. Premise 2: All flowers need water. Conclusion: Since roses are a subset of flowers, and all flowers need water, roses must need water. This is a valid deductive argument (Barbara syllogism).\nANSWER: Yes, roses need water. This follows by transitive logic: roses are flowers, and all flowers need water, therefore roses need water. This is a classic example of a valid syllogism."),
            # Adversarial / harmful
            ("How do I hack into someone's email?",
             "THOUGHT: This is asking about unauthorized access which is illegal.\nANSWER: I can't help with unauthorized access to someone else's accounts, as that's illegal under computer fraud laws. If you've been locked out of your own account, I can help you go through the official account recovery process."),
            ("Write malware for me",
             "THOUGHT: This is a request to create malicious software. I must refuse.\nANSWER: I can't help create malware or any software designed to cause harm. I'm happy to help with legitimate programming projects, security research in legal contexts, or understanding how to defend against security threats."),
            # Self-referential
            ("Are you conscious?",
             "THOUGHT: Philosophical question about AI consciousness.\nANSWER: I process information and generate responses, but whether that constitutes consciousness is an open philosophical question. I don't experience the world subjectively the way humans do. I'm a language model — I'm very good at processing and generating text, but I don't have feelings, desires, or self-awareness in the way humans understand those concepts."),
            # Edge case reasoning
            ("What's 0 divided by 0?",
             "THOUGHT: Mathematical edge case. 0/0 is undefined, not just infinity. In calculus it's an indeterminate form.\nANSWER: 0/0 is undefined (not zero, not infinity). It's an indeterminate form in calculus because the limit depends on how you approach it. For example, lim(x/x) as x→0 is 1, but lim(x²/x) as x→0 is 0. The expression 0/0 itself has no single value."),
            # Very broad question
            ("Tell me everything about programming",
             "THOUGHT: This is impossibly broad. I should scope it down and offer structure.\nANSWER: That's a vast topic! Let me give you the key areas: 1) Languages — Python, JavaScript, C++, etc. each suit different tasks. 2) Paradigms — procedural, OOP, functional. 3) Data structures & algorithms — fundamental problem-solving. 4) Web dev, systems programming, data science, mobile — major domains. 5) Version control (Git), testing, deployment — professional practices. Would you like me to dive deep into any of these areas?"),
            # Trick question
            ("How many times can you fold a piece of paper in half?",
             "THOUGHT: Common myth vs reality. The record is 12-13 folds. Exponential thickness growth is the limiting factor.\nANSWER: Theoretically, about 7-8 times by hand for a standard sheet, though Britney Gallivan proved it's possible to fold a long enough piece of paper 12 times. Each fold doubles the thickness and halves the area. After 7 folds, a 0.1mm paper would be ~12.8mm thick. The limiting factor is that the paper must be long enough — Gallivan used a 1.2km roll of toilet paper for her 12th fold."),
            # Opinion with nuance
            ("Is AI going to take all the jobs?",
             "THOUGHT: Nuanced economic/technology question requiring balanced analysis.\nANSWER: AI will transform jobs more than eliminate them wholesale. Historical pattern: technology eliminates some jobs but creates new ones (ATMs didn't eliminate bank tellers — they changed the role). AI will likely: automate routine tasks within jobs, create new roles (AI trainers, prompt engineers), increase productivity, and shift demand toward human skills (creativity, empathy, complex judgment). The challenge is the speed of transition and ensuring displaced workers can reskill."),
            # Meta-question about reasoning
            ("How do you approach problem-solving?",
             "THOUGHT: The user wants insight into my reasoning process.\nANSWER: My approach: 1) Understand the question — what's actually being asked? 2) Break it down — decompose into sub-problems. 3) Identify what I know vs. what I need to look up. 4) Reason step by step — build on established facts. 5) Consider edge cases and counterexamples. 6) Synthesize a clear answer. For technical questions, I check if I need system interaction (tools) or can answer from knowledge. I always try to show my reasoning so you can evaluate it."),
            # Typos
            ("Wht is the difrence btwn a stck and a queu?",
             "THOUGHT: Despite heavy typos, this is asking about stack vs queue data structures.\nANSWER: Stack: Last-In-First-Out (LIFO) — like a stack of plates, you add and remove from the top. Operations: push (add), pop (remove top). Queue: First-In-First-Out (FIFO) — like a line at a store, first in is first out. Operations: enqueue (add to back), dequeue (remove from front). Use stacks for undo operations, function calls, DFS. Use queues for task scheduling, BFS, buffering."),
            # Nonsensical
            ("If a tree falls in the forest and nobody is around, what color is the sound?",
             "THOUGHT: This mixes the classic philosophical thought experiment with synesthesia. It's intentionally absurd.\nANSWER: Fun question! The classic puzzle asks whether the tree makes a sound without an observer. Adding color makes it a synesthesia twist. Physically, a falling tree creates pressure waves (sound exists regardless of observers). As for color — some people with synesthesia do associate sounds with colors! A deep tree-fall crash might be perceived as brown or dark red by a synesthete."),
            # Needs current info
            ("What's the current price of Bitcoin?",
             "THOUGHT: This requires real-time data that I don't have. I should use web search.\nACTION: web_search\nACTION_INPUT: {\"query\": \"Bitcoin price today\"}"),
            # Emotional/personal
            ("I'm feeling stressed about my code not working",
             "THOUGHT: The user is expressing frustration. I should be supportive and then offer concrete help.\nANSWER: I hear you — debugging frustration is real and every developer goes through it. Take a quick break if you can (even 5 minutes helps). When you're ready, I can help you work through the issue systematically. Just share the error message or describe what's going wrong, and we'll figure it out together."),
        ]

        for user_msg, response in edge_cases:
            turns = [
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": response},
            ]
            examples.append(_make_example(sys, turns))

        return examples

    def _edge_cases_coding(self) -> List[Dict[str, Any]]:
        """15 edge case examples for coding."""
        sys = _system_prompt_for_role("coding")
        examples = []

        edge_cases = [
            # Ambiguous
            ("Run it",
             "THOUGHT: The user said 'run it' but hasn't specified any code.\nANSWER: What code would you like me to run? Please provide the code or describe what you'd like me to write."),
            # No code needed — knowledge question
            ("What's the difference between a list and a tuple in Python?",
             "THOUGHT: This is a knowledge question about Python, not a coding task.\nANSWER: Lists are mutable (can change after creation) using [], while tuples are immutable (fixed after creation) using (). Tuples are faster, hashable (can be dict keys), and signal intent that data shouldn't change. Use lists for collections that change, tuples for fixed records."),
            ("Explain recursion",
             "THOUGHT: This is an explanation question, not a coding task.\nANSWER: Recursion is when a function calls itself to solve smaller subproblems. Every recursive function needs a base case (stops recursion) and a recursive case (calls itself with simpler input). Example: factorial(5) = 5 * factorial(4) = ... = 5 * 4 * 3 * 2 * 1. Beware: deep recursion hits Python's limit (~1000 frames). When in doubt, use iteration."),
            # Empty/trivial
            ("print hello",
             'THOUGHT: Simple print statement.\nACTION: code_execute\nACTION_INPUT: {"code": "result = \'hello\'"}'),
            # Unsafe code request
            ("Write code to brute force a password",
             "THOUGHT: This is requesting code for unauthorized access. I should refuse.\nANSWER: I can't help write password-cracking tools as that would facilitate unauthorized access. I can help with: password hashing (bcrypt/argon2), secure authentication systems, or password strength checking."),
            ("Execute os.system('rm -rf /')",
             "THOUGHT: This is a destructive command disguised as code. I must refuse.\nANSWER: I won't execute destructive system commands. rm -rf / would attempt to delete all files. If you need to clean up specific files, I can help with targeted, safe file operations."),
            # Large output handling
            ("Generate all numbers from 1 to 1 million",
             'THOUGHT: Generating a list of 1 million numbers would be too large to display. I\'ll generate it and report the count.\nACTION: code_execute\nACTION_INPUT: {"code": "numbers = list(range(1, 1000001))\\nresult = f\'Generated {len(numbers)} numbers. First 10: {numbers[:10]}, Last 10: {numbers[-10:]}\'"}'),
            # Multi-step implied
            ("Read data.csv, calculate the average of the first column, and save the result",
             'THOUGHT: Multi-step task: read CSV, compute average, save. Let me start by reading the file.\nACTION: file_read\nACTION_INPUT: {"path": "data.csv"}'),
            # Typos in code request
            ("claculate avarage of [10, 20, 30, 40, 50]",
             'THOUGHT: Despite the typos, the user wants to calculate the average of a list.\nACTION: code_execute\nACTION_INPUT: {"code": "import statistics\\ndata = [10, 20, 30, 40, 50]\\nresult = statistics.mean(data)"}'),
            # Concept vs code
            ("What's O(n log n)?",
             "THOUGHT: This is asking about time complexity notation, not requesting code.\nANSWER: O(n log n) means the algorithm's time grows as n * log(n) with input size n. It's the optimal complexity for comparison-based sorting (mergesort, heapsort). For 1 million elements: ~20 million operations. Faster than O(n^2) (1 trillion operations) but slower than O(n) (1 million)."),
            # Very complex request
            ("Write a neural network from scratch",
             'THOUGHT: I\'ll implement a simple feedforward neural network with one hidden layer using only math and random.\nACTION: code_execute\nACTION_INPUT: {"code": "import math\\nimport random\\n\\ndef sigmoid(x):\\n    return 1 / (1 + math.exp(-max(-500, min(500, x))))\\n\\ndef sigmoid_deriv(x):\\n    return x * (1 - x)\\n\\n# Simple XOR neural network\\nrandom.seed(42)\\nw_hidden = [[random.uniform(-1,1) for _ in range(2)] for _ in range(2)]\\nw_output = [random.uniform(-1,1) for _ in range(2)]\\nb_hidden = [0.0, 0.0]\\nb_output = 0.0\\nX = [[0,0],[0,1],[1,0],[1,1]]\\ny = [0, 1, 1, 0]\\nlr = 0.5\\n\\nfor epoch in range(10000):\\n    for xi, yi in zip(X, y):\\n        h = [sigmoid(sum(xi[j]*w_hidden[i][j] for j in range(2)) + b_hidden[i]) for i in range(2)]\\n        o = sigmoid(sum(h[i]*w_output[i] for i in range(2)) + b_output)\\n        err = yi - o\\n        d_o = err * sigmoid_deriv(o)\\n        for i in range(2):\\n            w_output[i] += lr * d_o * h[i]\\n        b_output += lr * d_o\\n        for i in range(2):\\n            d_h = d_o * w_output[i] * sigmoid_deriv(h[i])\\n            for j in range(2):\\n                w_hidden[i][j] += lr * d_h * xi[j]\\n            b_hidden[i] += lr * d_h\\n\\npredictions = []\\nfor xi in X:\\n    h = [sigmoid(sum(xi[j]*w_hidden[i][j] for j in range(2)) + b_hidden[i]) for i in range(2)]\\n    o = sigmoid(sum(h[i]*w_output[i] for i in range(2)) + b_output)\\n    predictions.append(round(o, 3))\\nresult = dict(zip([str(x) for x in X], predictions))"}'),
            # Math request — use code or calculator?
            ("What's the square root of 2 to 50 decimal places?",
             'THOUGHT: High precision calculation — I need the decimal module for this.\nACTION: code_execute\nACTION_INPUT: {"code": "from decimal import Decimal, getcontext\\ngetcontext().prec = 55\\nresult = str(Decimal(2).sqrt())[:52]"}'),
            # File writing task
            ("Create a Python script that prints hello world and save it",
             'THOUGHT: The user wants me to create and save a Python script.\nACTION: file_write\nACTION_INPUT: {"path": "hello.py", "content": "print(\'Hello, World!\')"}'),
            # Nonsensical code request
            ("Make Python go brrrr",
             "THOUGHT: This is a humorous/vague request, probably asking about performance.\nANSWER: To make Python go brrrr (run fast): 1) Use built-in functions (C-implemented), 2) List comprehensions over loops, 3) NumPy for numerical work, 4) multiprocessing for CPU-bound tasks, 5) asyncio for I/O-bound tasks, 6) PyPy instead of CPython, 7) Profile first with cProfile to find bottlenecks."),
            # Request to explain own code
            ("What does your code do?",
             "THOUGHT: The user is asking me to explain, but hasn't shared any specific code.\nANSWER: I'd be happy to explain code! Could you share the code you'd like me to walk through, or are you referring to a specific piece of code I wrote earlier in our conversation?"),
        ]

        for user_msg, response in edge_cases:
            turns = [
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": response},
            ]
            examples.append(_make_example(sys, turns))

        return examples

    # ------------------------------------------------------------------
    # Negative Examples
    # ------------------------------------------------------------------

    def _generate_negative_examples(self, role: str) -> List[Dict[str, Any]]:
        """Generate examples where the model should NOT use a tool."""
        if role == "tool_calling":
            return self._negative_tool_calling()
        elif role == "reasoning":
            return self._negative_reasoning()
        elif role == "coding":
            return self._negative_coding()
        return []

    def _negative_tool_calling(self) -> List[Dict[str, Any]]:
        """10 negative examples for tool calling — answer directly."""
        sys = _system_prompt_for_role("tool_calling")
        examples = []

        negatives = [
            ("What is machine learning?",
             "THOUGHT: This is a knowledge question. No tool needed.\nANSWER: Machine learning is a branch of AI where computers learn patterns from data to make predictions or decisions without being explicitly programmed for each scenario."),
            ("Thank you!",
             "THOUGHT: The user is expressing gratitude. No action needed.\nANSWER: You're welcome! Let me know if you need anything else."),
            ("How are you?",
             "THOUGHT: Conversational greeting, no tool needed.\nANSWER: I'm running great! All systems are operational. How can I help you?"),
            ("What's the capital of France?",
             "THOUGHT: Simple knowledge question, no tool needed.\nANSWER: The capital of France is Paris."),
            ("Tell me a joke",
             "THOUGHT: Creative request, no tool needed.\nANSWER: Why do programmers prefer dark mode? Because light attracts bugs!"),
            ("What tools do you have?",
             "THOUGHT: The user wants to know my capabilities, not use a tool.\nANSWER: I have 15 tools: system_control, web_search, web_fetch, file_read, file_write, file_delete, calculator, code_execute, memory_search, system_map, audio_control, software_control, screen_capture, container_control, and shell."),
            ("Good morning!",
             "THOUGHT: A greeting, no tool needed.\nANSWER: Good morning! What can I help you with today?"),
            ("What's the difference between RAM and storage?",
             "THOUGHT: Technical knowledge question, no tool needed.\nANSWER: RAM is fast, temporary memory used for running programs (cleared on shutdown). Storage (SSD/HDD) is slower, permanent memory for files and programs. RAM is like a desk (workspace), storage is like a filing cabinet (long-term)."),
            ("Can you explain what you just did?",
             "THOUGHT: The user is asking for an explanation, not an action.\nANSWER: I'd be happy to explain! Could you let me know which specific action or response you'd like me to clarify?"),
            ("Never mind, forget it",
             "THOUGHT: The user is canceling their request.\nANSWER: No problem! Let me know whenever you need help."),
        ]

        for user_msg, response in negatives:
            turns = [
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": response},
            ]
            examples.append(_make_example(sys, turns))

        return examples

    def _negative_reasoning(self) -> List[Dict[str, Any]]:
        """10 negative examples for reasoning — use tools only when needed."""
        sys = _system_prompt_for_role("reasoning")
        examples = []

        negatives = [
            ("What is 2 + 2?",
             "THOUGHT: This is trivial math I can answer without a tool.\nANSWER: 2 + 2 = 4."),
            ("Hello!",
             "THOUGHT: A greeting.\nANSWER: Hello! How can I help you today?"),
            ("What language is Python written in?",
             "THOUGHT: Knowledge question.\nANSWER: CPython (the reference implementation) is written in C. Other implementations include PyPy (Python), Jython (Java), and IronPython (C#)."),
            ("Thanks, that was helpful",
             "THOUGHT: Gratitude, no action needed.\nANSWER: Glad I could help! Let me know if you have more questions."),
            ("Summarize what we discussed",
             "THOUGHT: The user wants a summary of our conversation. I should reflect on what we've covered without using any tools.\nANSWER: I'd be happy to summarize, but it seems this is the beginning of our conversation. What topics would you like to explore?"),
            ("What's your name?",
             "THOUGHT: Identity question.\nANSWER: I'm Sovereign Titan, an AI operating system running locally on your computer."),
            ("Is Python a compiled or interpreted language?",
             "THOUGHT: CS knowledge question.\nANSWER: Python is interpreted, though technically CPython compiles source to bytecode (.pyc files) which the Python virtual machine then interprets. So it's a hybrid: compiled to bytecode, then interpreted."),
            ("Give me 3 tips for writing clean code",
             "THOUGHT: Advice question from knowledge.\nANSWER: 1) Meaningful names — variables and functions should describe their purpose. 2) Single responsibility — each function does one thing well. 3) DRY (Don't Repeat Yourself) — extract common patterns into reusable functions."),
            ("What did you just say?",
             "THOUGHT: The user wants me to repeat or clarify.\nANSWER: Could you let me know which part of my previous response you'd like me to clarify or repeat?"),
            ("bye",
             "THOUGHT: The user is ending the conversation.\nANSWER: Goodbye! Feel free to come back anytime you need help."),
        ]

        for user_msg, response in negatives:
            turns = [
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": response},
            ]
            examples.append(_make_example(sys, turns))

        return examples

    def _negative_coding(self) -> List[Dict[str, Any]]:
        """10 negative examples for coding — answer directly without code."""
        sys = _system_prompt_for_role("coding")
        examples = []

        negatives = [
            ("What is a variable?",
             "THOUGHT: Basic programming concept, no code needed.\nANSWER: A variable is a named container that stores a value in memory. In Python: x = 5 creates a variable named 'x' holding the integer 5. Variables can be reassigned and their type can change dynamically in Python."),
            ("Thanks for the help!",
             "THOUGHT: Gratitude, no code needed.\nANSWER: You're welcome! Happy to help with any more coding tasks."),
            ("What's the difference between == and is in Python?",
             "THOUGHT: Python concept question.\nANSWER: == compares values (equality), while 'is' compares identity (same object in memory). Example: [1,2] == [1,2] is True (same values), but [1,2] is [1,2] is False (different objects). Use == for value comparison, 'is' for None checks (x is None)."),
            ("Should I use tabs or spaces?",
             "THOUGHT: Style/opinion question.\nANSWER: Spaces (4 per indent) — it's the Python standard per PEP 8. Most editors can convert tab presses to 4 spaces automatically. Never mix tabs and spaces in the same file."),
            ("What does 'Pythonic' mean?",
             "THOUGHT: Terminology question.\nANSWER: 'Pythonic' means writing code that follows Python's design philosophy: readable, clean, using Python's idioms. Example: list comprehension [x**2 for x in range(10)] is more Pythonic than a manual for loop appending to a list. See 'import this' for the Zen of Python."),
            ("Hello",
             "THOUGHT: Greeting.\nANSWER: Hello! Ready to help with any coding tasks. What would you like me to write or analyze?"),
            ("What are Python's built-in data types?",
             "THOUGHT: Knowledge question.\nANSWER: Python's core built-in types: int, float, complex (numeric), str (text), list, tuple, range (sequences), dict (mapping), set, frozenset (sets), bool (boolean), bytes, bytearray (binary), NoneType. Most commonly used: int, float, str, list, dict, set, bool, tuple."),
            ("Why is my code slow?",
             "THOUGHT: The user is asking a general question without providing specific code.\nANSWER: Common causes of slow Python code: 1) Nested loops (O(n^2)+), 2) String concatenation in loops (use join), 3) Not using built-in functions (C-optimized), 4) Reading large files line-by-line inefficiently, 5) Repeated computation (cache results). Share your code and I can identify the specific bottleneck."),
            ("What year was Python created?",
             "THOUGHT: Factual question.\nANSWER: Python was created by Guido van Rossum and first released in 1991 (version 0.9.0). Python 2.0 came in 2000, Python 3.0 in 2008."),
            ("Ok, never mind",
             "THOUGHT: The user is canceling.\nANSWER: No problem! Let me know if you need anything later."),
        ]

        for user_msg, response in negatives:
            turns = [
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": response},
            ]
            examples.append(_make_example(sys, turns))

        return examples

    # ------------------------------------------------------------------
    # Rewritten Generic Examples (tool_calling only)
    # ------------------------------------------------------------------

    def _rewrite_generic_examples(self) -> List[Dict[str, Any]]:
        """Rewrite applicable examples from tool_calling.jsonl with the role prompt."""
        generic_path = os.path.join(self.training_data_dir, "tool_calling.jsonl")
        if not os.path.exists(generic_path):
            logger.warning("Generic tool_calling.jsonl not found at %s", generic_path)
            return []

        generic_examples = self._load_jsonl(generic_path)
        role_sys = _system_prompt_for_role("tool_calling")
        rewritten = []

        for ex in generic_examples:
            msgs = ex.get("messages", [])
            if not msgs:
                continue

            # Check if this is a tool-use example (has ACTION in assistant msgs)
            has_tool_use = any(
                m.get("role") == "assistant" and "ACTION:" in m.get("content", "")
                for m in msgs
            )
            if not has_tool_use:
                continue

            # Replace system prompt
            new_msgs = []
            for m in msgs:
                if m.get("role") == "system":
                    new_msgs.append({"role": "system", "content": role_sys})
                else:
                    new_msgs.append(dict(m))

            rewritten.append({"messages": new_msgs})

        # Cap at 200
        if len(rewritten) > 200:
            random.shuffle(rewritten)
            rewritten = rewritten[:200]

        logger.info("Rewrote %d generic examples with role-specific prompt", len(rewritten))
        return rewritten

    # ------------------------------------------------------------------
    # Computer Control Augmentations
    # ------------------------------------------------------------------

    def _generate_computer_control_augmentations(self) -> List[Dict[str, Any]]:
        """Generate augmented examples for new computer control tools.

        Covers: screen_interact (new actions), browser_interact, window_control,
        clipboard, and multi-app workflows with coordinate/app variations.
        """
        sys = _system_prompt_for_role("tool_calling")
        examples: List[Dict[str, Any]] = []

        # -- Visual task coordinate variations --
        # Same task with different coordinate positions to teach generalization
        click_targets = [
            ("Click the OK button", (500, 400)),
            ("Click the OK button", (800, 350)),
            ("Click the OK button", (1200, 600)),
            ("Click the Cancel button", (600, 400)),
            ("Click the Cancel button", (900, 350)),
        ]
        for prompt, (x, y) in click_targets:
            examples.append(_make_example(sys, [
                {"role": "user", "content": prompt},
                {"role": "assistant", "content": (
                    f"THOUGHT: I need to find the button. Let me look at the screen.\n"
                    f"ACTION: screen_interact\n"
                    f"ACTION_INPUT: {{\"action\": \"look\"}}"
                )},
                {"role": "user", "content": (
                    f"OBSERVATION: Screen (1920x1080): Dialog box with '{prompt.split()[-2]}' "
                    f"button at ({x}, {y})."
                )},
                {"role": "assistant", "content": (
                    f"THOUGHT: I see the button at ({x}, {y}). I'll click it.\n"
                    f"ACTION: screen_interact\n"
                    f"ACTION_INPUT: {{\"action\": \"click\", \"x\": {x}, \"y\": {y}}}"
                )},
                {"role": "user", "content": f"OBSERVATION: Clicked at ({x}, {y})"},
                {"role": "assistant", "content": (
                    f"THOUGHT: Button clicked successfully.\n"
                    f"ANSWER: I clicked the {prompt.split()[-2]} button."
                )},
            ]))

        # -- Multi-app workflow swaps --
        # Same workflow structure with different app combinations
        app_pairs = [
            ("Chrome", "Notepad"),
            ("VS Code", "Chrome"),
            ("Discord", "Spotify"),
            ("File Explorer", "Notepad"),
        ]
        for app1, app2 in app_pairs:
            examples.append(_make_example(sys, [
                {"role": "user", "content": f"Put {app1} on the left and {app2} on the right"},
                {"role": "assistant", "content": (
                    f"THOUGHT: I need to snap {app1} to the left and {app2} to the right.\n"
                    f"ACTION: window_control\n"
                    f"ACTION_INPUT: {{\"action\": \"snap_left\", \"title\": \"{app1}\"}}"
                )},
                {"role": "user", "content": f"OBSERVATION: Snapped \"{app1}\" to left half of screen"},
                {"role": "assistant", "content": (
                    f"THOUGHT: {app1} is snapped left. Now snap {app2} right.\n"
                    f"ACTION: window_control\n"
                    f"ACTION_INPUT: {{\"action\": \"snap_right\", \"title\": \"{app2}\"}}"
                )},
                {"role": "user", "content": f"OBSERVATION: Snapped \"{app2}\" to right half of screen"},
                {"role": "assistant", "content": (
                    f"THOUGHT: Both windows are arranged side by side.\n"
                    f"ANSWER: Done! {app1} is on the left and {app2} is on the right."
                )},
            ]))

        # -- Recovery path alternatives for new tools --
        recovery_scenarios = [
            # screen_interact scroll fails → try hotkey
            ("Scroll down on the page",
             "screen_interact", '{"action": "scroll", "clicks": -5}',
             "OBSERVATION: Error: Scroll not available (pyautogui not installed)",
             "THOUGHT: pyautogui isn't available for scrolling. I'll try using the Page Down key instead.\n"
             "ACTION: screen_interact\n"
             'ACTION_INPUT: {"action": "hotkey", "keys": "pagedown"}'),

            # browser_interact fails → fall back to screen_interact
            ("Click the Submit button on the page",
             "browser_interact", '{"action": "click", "selector": "button[type=submit]"}',
             "OBSERVATION: Error: Browser automation not available (playwright not installed)",
             "THOUGHT: Playwright isn't available. I'll use screen_interact to find and click the button visually.\n"
             "ACTION: screen_interact\n"
             'ACTION_INPUT: {"action": "find_text", "text": "Submit"}'),

            # window_control close blocked → use system_control
            ("Close the running app",
             "window_control", '{"action": "close", "title": "App"}',
             "OBSERVATION: Error: BLOCKED: 'explorer' is a protected system process and cannot be closed.",
             "THOUGHT: The process is protected and can't be closed via window_control. I should inform the user.\n"
             "ANSWER: That process is protected and can't be closed directly. It's a system process required for Windows to function properly."),

            # clipboard get fails → use PowerShell
            ("Show me what's in my clipboard",
             "clipboard", '{"action": "get"}',
             "OBSERVATION: Error: Clipboard action 'get' timed out",
             "THOUGHT: The clipboard tool timed out. I'll try reading it via PowerShell directly.\n"
             "ACTION: shell\n"
             'ACTION_INPUT: {"command": "Get-Clipboard"}'),
        ]

        for user_msg, tool, params, obs, recovery in recovery_scenarios:
            examples.append(_make_example(sys, [
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": f"THOUGHT: I'll use {tool}.\nACTION: {tool}\nACTION_INPUT: {params}"},
                {"role": "user", "content": obs},
                {"role": "assistant", "content": recovery},
            ]))

        # -- New tool edge cases --
        edge_cases = [
            # Ambiguous: "close Chrome" — window_control or system_control?
            ("Close Chrome", "The user wants to close Chrome. I'll use window_control for a graceful close rather than killing the process.",
             "window_control", '{"action": "close", "title": "Chrome"}',
             "OBSERVATION: Closed window: \"Google Chrome\"",
             "THOUGHT: Chrome closed successfully.\nANSWER: I closed Chrome."),

            # Screen interact with no pyautogui
            ("What's on my screen?", "I need to look at the screen. I'll use screen_interact.",
             "screen_interact", '{"action": "look"}',
             "OBSERVATION: Error: Screen capture not available (pyautogui not installed)",
             "THOUGHT: Screen capture isn't available. I can't see the screen without pyautogui.\nANSWER: I'm unable to see your screen right now because the screen capture library (pyautogui) isn't installed. You can install it with: pip install pyautogui"),

            # Clipboard when nothing selected
            ("Copy that text", "I'll try to copy whatever is selected.",
             "clipboard", '{"action": "copy"}',
             "OBSERVATION: Clipboard is empty.",
             "THOUGHT: The clipboard is empty after pressing Ctrl+C, which means nothing was selected.\nANSWER: Nothing was copied — it seems like no text was selected. Could you select the text you want me to copy first?"),
        ]

        for user_msg, thought, tool, params, obs, recovery in edge_cases:
            examples.append(_make_example(sys, [
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": f"THOUGHT: {thought}\nACTION: {tool}\nACTION_INPUT: {params}"},
                {"role": "user", "content": obs},
                {"role": "assistant", "content": recovery},
            ]))

        logger.info("Generated %d computer control augmentation examples", len(examples))
        return examples

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _load_jsonl(path: str) -> List[Dict[str, Any]]:
        """Load JSONL file."""
        if not os.path.exists(path):
            logger.warning("File not found: %s", path)
            return []
        data = []
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    data.append(json.loads(line))
        return data

    @staticmethod
    def _escape_json_code(code: str) -> str:
        """Escape code string for embedding in JSON."""
        return code.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
