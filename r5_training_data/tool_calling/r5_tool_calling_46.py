"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 46).

Nums 3900-3919 (20 examples).
Focus: edge cases, ambiguous requests, implicit tool selection, varied phrasings.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt

EXAMPLES: List[Dict] = [

    # 3900: ambiguous "open" --- app vs website
    _tc(3900, "Open Twitter",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Twitter/X likely means the website\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact to navigate to x.com. (Risk: Low, Time: Fast)\n"
        "Option B: system_control to launch a Twitter desktop app. (Risk: Medium, app may not be installed)\n"
        "Selection: Option A --- Twitter is primarily a web app; browser navigation is reliable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Opens x.com in the browser and confirms navigation.\n\n"
        "ACTION: browser_interact\n"
        "ACTION_INPUT: {\"action\": \"navigate\", \"url\": \"https://x.com\"}"),

    # 3901: implicit calculation
    _tc(3901, "I have 3 monitors at $450 each and tax is 8.25%, what's the total?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- arithmetic is deterministic\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with 3 * 450 * 1.0825. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute for the same math. (Risk: Low, unnecessary overhead)\n"
        "Selection: Option A --- calculator is the right tool for a single expression.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 1461.375 ($1,461.38 rounded).\n\n"
        "ACTION: calculator\n"
        "ACTION_INPUT: {\"expression\": \"3 * 450 * 1.0825\"}"),

    # 3902: implicit web search
    _tc(3902, "When did Python 3.13 come out?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- release dates may be after training cutoff\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for Python 3.13 release date. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, may be wrong if post-cutoff)\n"
        "Selection: Option A --- web search confirms the exact release date.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Python 3.13.0 release date (October 2024).\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"Python 3.13 release date\"}"),

    # 3903: implicit code execution
    _tc(3903, "What's the fibonacci sequence up to 20 numbers?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- Fibonacci is well-known but generating 20 terms from memory is error-prone\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute to generate the sequence. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from memory. (Risk: Medium, easy to miscount or typo a term)\n"
        "Selection: Option A --- code execution guarantees correct values.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, ... 4181].\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"fib = [0, 1]\\nfor _ in range(18):\\n    fib.append(fib[-1] + fib[-2])\\nfib\"}"),

    # 3904: implicit file read
    _tc(3904, "What's in the error log?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- log contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read on logs/error.log. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-Content. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- file_read is the dedicated tool for reading file contents.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns error log contents with timestamps and error messages.\n\n"
        "ACTION: file_read\n"
        "ACTION_INPUT: {\"path\": \"logs/error.log\"}"),

    # 3905: vague request that needs clarification but can be handled
    _tc(3905, "check my stuff",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- vague request, interpreting as system health check\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map summary for a general system overview. (Risk: Low, Time: Fast)\n"
        "Option B: Ask for clarification. (Risk: Low, but delays action)\n"
        "Selection: Option A --- a system summary is the most useful default interpretation.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns CPU, RAM, GPU, disk, and network status summary.\n\n"
        "ACTION: system_map\n"
        "ACTION_INPUT: {\"query_type\": \"summary\"}"),

    # 3906: request with typo
    _tc(3906, "opne discord",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- user clearly means 'open Discord' despite typo\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control to launch Discord. (Risk: Low, Time: Fast)\n"
        "Option B: Ask for clarification on typo. (Risk: Low, unnecessary pedantry)\n"
        "Selection: Option A --- intent is clear despite the typo.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Launches Discord and returns PID.\n\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Discord\"}"),

    # 3907: implicit shell command
    _tc(3907, "How much free space is on my D drive?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk usage is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-PSDrive D for free/used/total. (Risk: Low, Time: Fast)\n"
        "Option B: system_map with disk query. (Risk: Low, may not filter to D:)\n"
        "Selection: Option A --- Get-PSDrive directly targets the specific drive letter.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns free, used, and total GB for the D: drive.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-PSDrive D | Select-Object @{N='FreeGB';E={[math]::Round($_.Free/1GB,1)}}, @{N='UsedGB';E={[math]::Round($_.Used/1GB,1)}}, @{N='TotalGB';E={[math]::Round(($_.Free+$_.Used)/1GB,1)}}\"}"),

    # 3908: request that could be direct answer or search
    _tc(3908, "What's the default port for PostgreSQL?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- PostgreSQL default port is stable, well-known knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for confirmation. (Risk: Low, unnecessary for stable knowledge)\n"
        "Selection: Option A --- database default ports have not changed in decades.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: PostgreSQL default port is **5432**. Other common database ports:\n\n| Database | Default Port |\n|----------|--------------|\n| PostgreSQL | 5432 |\n| MySQL | 3306 |\n| MongoDB | 27017 |\n| Redis | 6379 |\n| SQL Server | 1433 |"),

    # 3909: multi-word app name
    _tc(3909, "Open Visual Studio Code",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- VS Code is a standard installed app\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control with launch action. (Risk: Low, Time: Fast)\n"
        "Option B: shell with code command. (Risk: Low, depends on PATH)\n"
        "Selection: Option A --- system_control handles app discovery and resolution.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Launches VS Code and returns PID.\n\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Visual Studio Code\"}"),

    # 3910: abbreviation handling
    _tc(3910, "open vscode",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- 'vscode' is a common alias for Visual Studio Code\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control with 'vscode' target. (Risk: Low, Time: Fast)\n"
        "Option B: shell with code.cmd. (Risk: Low, depends on PATH)\n"
        "Selection: Option A --- system_control resolves common app aliases.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Resolves 'vscode' to Visual Studio Code and launches it.\n\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"vscode\"}"),

    # 3911: implicit memory search
    _tc(3911, "What was that command you showed me yesterday for git?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- session history is episodic data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: memory_search for git command from yesterday. (Risk: Low, Time: Fast)\n"
        "Option B: Ask user to clarify which command. (Risk: Low, but delays)\n"
        "Selection: Option A --- memory_search can retrieve past interactions.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns the git command from yesterday's session memory.\n\n"
        "ACTION: memory_search\n"
        "ACTION_INPUT: {\"query\": \"git command yesterday\"}"),

    # 3912: compound request
    _tc(3912, "What time is it and how's the weather?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- both time and weather are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clock first for time, then web_search for weather. (Risk: Low, Time: Medium)\n"
        "Option B: web_search for both. (Risk: Medium, web search doesn't know local time)\n"
        "Selection: Option A --- clock gives precise local time, then weather search follows.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current date, time, and timezone.\n\n"
        "ACTION: clock\n"
        "ACTION_INPUT: {}"),

    # 3913: emoji/special chars in request
    _tc(3913, "Search for the Python release schedule",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- release schedule details change with new announcements\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for Python release schedule. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, may be outdated)\n"
        "Selection: Option A --- web search gets the latest schedule including upcoming releases.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns release dates for 3.13, 3.14, 3.15 with EOL dates.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"Python release schedule 2025 2026\"}"),

    # 3914: request with "please"
    _tc(3914, "Could you please open the file manager?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- File Explorer is a standard Windows app\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control to launch explorer. (Risk: Low, Time: Fast)\n"
        "Option B: shell with explorer.exe. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is the dedicated app launcher.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Launches File Explorer and returns PID.\n\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"explorer\"}"),

    # 3915: chained question
    _tc(3915, "Is Redis running and if so what port?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- process state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Process + Get-NetTCPConnection conditional. (Risk: Low, Time: Fast)\n"
        "Option B: shell with separate process and port checks. (Risk: Low, two commands)\n"
        "Selection: Option A --- single PowerShell pipeline checks both process and port.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns either 'Redis running on port X' or 'Redis is NOT running'.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$proc = Get-Process redis-server -ErrorAction SilentlyContinue; if ($proc) { $port = (Get-NetTCPConnection -OwningProcess $proc.Id -State Listen).LocalPort; \\\"Redis running (PID $($proc.Id)) on port $port\\\" } else { 'Redis is NOT running' }\"}"),

    # 3916: implicit tool from domain knowledge
    _tc(3916, "How many stars does our GitHub repo have?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- GitHub stats change constantly\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with gh api to query repo stats. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch the GitHub repo page. (Risk: Low, more data to parse)\n"
        "Selection: Option A --- gh api returns structured JSON with exact counts.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns stars, forks, and open issues counts.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"gh api repos/TechWpj/sovereign --jq '.stargazers_count,.forks_count,.open_issues_count'\"}"),

    # 3917: request needing format interpretation
    _tc(3917, "192.168.1.1 --- is it up?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network reachability is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Test-Connection for ICMP ping. (Risk: Low, Time: Fast)\n"
        "Option B: shell with ping. (Risk: Low, verbose output)\n"
        "Selection: Option A --- Test-Connection -Quiet returns clean boolean.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns True (host reachable) or False (host down).\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Test-Connection 192.168.1.1 -Count 3 -Quiet\"}"),

    # 3918: request with implicit context
    _tc(3918, "Run it again",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- 'it' refers to previous action in session context\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to re-run the most likely previous command (pytest). (Risk: Low, Time: Medium)\n"
        "Option B: Ask for clarification. (Risk: Low, delays action)\n"
        "Selection: Option A --- context suggests re-running the test suite.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns test pass/fail count from pytest re-run.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pytest tests/ -x -q\"}"),

    # 3919: multi-step: close everything and prepare for shutdown
    _mt(3919, "I'm done for the day, close everything and shut down in 5 minutes",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- process termination and shutdown are standard OS operations\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to stop apps, then schedule shutdown. (Risk: Low, Time: Fast)\n"
        "Option B: system_control to kill each app individually. (Risk: Low, more steps)\n"
        "Selection: Option A --- Stop-Process in batch handles multiple apps efficiently.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Terminates Discord, Spotify, and Chrome processes.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Stop-Process -Name discord,spotify,chrome -Force -ErrorAction SilentlyContinue; echo 'Closed Discord, Spotify, Chrome'\"}\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: Closed Discord, Spotify, Chrome<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- shutdown scheduling is a standard OS operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with shutdown /s /t 300. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- shutdown command with delay is the standard approach.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Schedules shutdown in 300 seconds with a notification message.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"shutdown /s /t 300 /c 'Sovereign Titan: Shutting down in 5 minutes. Good night!'\"}\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: <|im_end|>\n"
        "<|im_start|>assistant\n"
        "ANSWER: All done for the day!\n\n- Closed Discord, Spotify, Chrome\n- Computer will shut down in **5 minutes**\n\nCancel with `shutdown /a` if you change your mind. Good night!\n"
        "<|im_end|>"),
]
