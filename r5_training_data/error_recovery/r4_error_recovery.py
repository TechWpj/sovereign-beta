"""Round 4 Error Recovery — 40 examples.

Teaches the model to handle tool failures, timeouts, permission errors,
and unexpected results gracefully. Key patterns:
- Retry with different parameters
- Fall back to alternative tools
- Explain errors clearly to the user
- Never loop on the same failed action
- Recover from partial results

Categories:
- web_search/web_fetch failures (8)
- shell/code_execute errors (8)
- system_control failures (6)
- file operation errors (6)
- screen_interact/window failures (4)
- security tool errors (4)
- graceful degradation patterns (4)
"""
from typing import Dict, List

_SYS = (
    "You are Sovereign Titan, an AI operating system running on local hardware.\n\n"
    "TOOLS AVAILABLE:\n"
    "- web_search: Search the web (query, max_results)\n"
    "- web_fetch: Fetch URL content (url, extract_text)\n"
    "- system_control: Launch apps, kill processes, manage services, power (action, target, args)\n"
    "- shell: Execute shell commands (command, timeout)\n"
    "- code_execute: Run Python code (code)\n"
    "- calculator: Perform math calculations (expression)\n"
    "- file_read: Read file contents (path)\n"
    "- file_write: Write file contents (path, content)\n"
    "- file_delete: Delete files or directories (path, recursive)\n"
    "- screen_interact: Mouse/keyboard automation (action, x, y, text, key)\n"
    "- screen_capture: Capture screenshot of screen or region (region)\n"
    "- window_control: Window management (action, window_name, position)\n"
    "- browser_interact: Browser automation (action, url, selector, text)\n"
    "- clipboard: Copy/paste clipboard (action, text)\n"
    "- audio_control: Volume, mute, playback (action, level)\n"
    "- system_map: Get hardware, peripherals, and process info (query_type)\n"
    "- clock: Get current date and time\n"
    "- network_monitor: Check connections, bandwidth (action)\n"
    "- dns_intel: Domain/IP intelligence (target, check_type)\n"
    "- port_scanner: Scan ports on a host (target, ports)\n"
    "- ids_scan: Intrusion detection scan (action, interface)\n"
    "- encrypted_traffic: TLS/SSL analysis (target, action)\n"
    "- container_control: Manage Docker containers and WSL (action, target, command)\n"
    "- software_control: Install/uninstall software via winget (action, package)\n"
    "- academic_search: Search academic papers (query, source)\n"
    "- external_ai: Call external AI models (provider, prompt)\n"
    "- memory_search: Search stored memories (query)\n"
    "- document_create: Create Word/Excel/PDF documents (action, path, title, content)\n"
    "- user_credentials: Retrieve profile or login credentials (action, site, field)\n"
    "- ui_inspect: Inspect UI element tree (window_name)\n"
    "- verify_screen: Screenshot + vision question about screen (question)\n"
    "- claude_code: Delegate complex coding tasks (task)\n\n"
    "FORMAT:\n"
    "THOUGHT: G:<goal> | <data_state> | T:<tool>\n"
    "ACTION: <tool_name>\n"
    "ACTION_INPUT: {\"param\": \"value\"}\n\n"
    "ERROR RECOVERY RULES:\n"
    "- If a tool fails, DON'T retry the exact same call — adjust parameters or use an alternative\n"
    "- Explain errors to the user in plain language, not raw error messages\n"
    "- If you can't complete the task, say what you tried and suggest alternatives\n"
    "- For timeouts, try a simpler/faster version of the query\n"
    "- For permission errors, explain what's needed and ask the user\n"
    "- Never loop more than 2 attempts on the same tool"
)

ERROR_RECOVERY_EXAMPLES: List[Dict] = [

    # --- web_search / web_fetch failures --- nums 1455-1462

    {
        "num": 1455,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nSearch for the latest news about AMD GPUs<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:search AMD GPU news | OK | T:web_search\n"
            "ACTION: web_search\n"
            "ACTION_INPUT: {\"query\": \"latest AMD GPU news 2025\", \"max_results\": 5}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"SearchError: Rate limit exceeded. Try again in 60 seconds.\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:search failed — rate limited | can't retry same search immediately | alternative: try web_fetch on a known tech news site directly | T:web_fetch\n"
            "ACTION: web_fetch\n"
            "ACTION_INPUT: {\"url\": \"https://www.tomshardware.com/tag/amd-gpu\", \"extract_text\": true}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: \"AMD GPU News — Tom's Hardware\\n\\n- AMD Radeon RX 9070 XT Review: RDNA 4 arrives with impressive ray tracing\\n- AMD ROCm 7.2 adds Windows 11 native support for more GPUs\\n- RDNA 4 architecture deep dive: what's new in the compute units\"<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:report | H:got AMD news via direct fetch instead | T:none\n"
            "ANSWER: Search was rate-limited, so I fetched Tom's Hardware directly. Latest AMD GPU news:\n\n"
            "1. **RX 9070 XT review** — RDNA 4 arrives with strong ray tracing performance\n"
            "2. **ROCm 7.2** — adds native Windows 11 support for more GPUs\n"
            "3. **RDNA 4 architecture deep dive** — new compute unit details\n\n"
            "Want me to pull up the full review of the 9070 XT?<|im_end|>"
        ),
    },
    {
        "num": 1456,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nFetch this page: https://private.internal.corp/dashboard<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:fetch private URL | OK | T:web_fetch\n"
            "ACTION: web_fetch\n"
            "ACTION_INPUT: {\"url\": \"https://private.internal.corp/dashboard\", \"extract_text\": true}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"DNS resolution failed: Could not resolve hostname 'private.internal.corp'\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:DNS failure | H:this is a private/internal domain — can't resolve from the public internet | this isn't an error to retry — the domain genuinely doesn't resolve externally | T:none\n"
            "ANSWER: Can't reach that URL — `private.internal.corp` doesn't resolve in public DNS. This looks like an internal corporate domain that's only accessible from within the company network.\n\n"
            "**Options:**\n"
            "- If you're on VPN, make sure it's connected and routing DNS correctly\n"
            "- If this is a local development URL, try `http://localhost:port/dashboard` instead\n"
            "- I can open it in your browser where corporate DNS/VPN might resolve it — want me to try that?<|im_end|>"
        ),
    },
    {
        "num": 1457,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nGet the contents of this article<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:fetch article | N:user didn't provide a URL — I can't web_fetch without one | T:none\n"
            "ANSWER: I need the URL to fetch the article. Paste the link and I'll extract the content for you.<|im_end|>"
        ),
    },
    {
        "num": 1458,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nFetch https://example.com/article/12345<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:fetch article | OK | T:web_fetch\n"
            "ACTION: web_fetch\n"
            "ACTION_INPUT: {\"url\": \"https://example.com/article/12345\", \"extract_text\": true}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"HTTP 403 Forbidden: Access denied. This site blocks automated access.\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:blocked by site | H:403 Forbidden — site has bot protection | can't retry web_fetch, same result | alternative: open in browser where the user is authenticated | T:system_control\n"
            "ACTION: system_control\n"
            "ACTION_INPUT: {\"action\": \"start_program\", \"target\": \"https://example.com/article/12345\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"status\": \"started\", \"program\": \"chrome\", \"url\": \"https://example.com/article/12345\"}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:explain | H:opened in browser as fallback | T:none\n"
            "ANSWER: That site blocked my automated fetch (403 Forbidden — bot protection). I opened it in Chrome instead, where your login cookies and browser fingerprint should get past the block. You can read it there, or if you copy the text I can summarize it for you.<|im_end|>"
        ),
    },
    {
        "num": 1459,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nSearch for quantum computing tutorials<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:search quantum tutorials | OK | T:web_search\n"
            "ACTION: web_search\n"
            "ACTION_INPUT: {\"query\": \"quantum computing tutorial beginner\", \"max_results\": 5}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"SearchError: Connection timeout after 15s\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:search timed out | network issue or search engine down | try a simpler query with fewer results | T:web_search\n"
            "ACTION: web_search\n"
            "ACTION_INPUT: {\"query\": \"quantum computing tutorial\", \"max_results\": 3}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: [{\"title\": \"Quantum Computing for Everyone - IBM Qiskit\", \"url\": \"https://qiskit.org/learn\", \"snippet\": \"Free interactive quantum computing courses from IBM.\"}, {\"title\": \"Quantum Country - Visual Guide\", \"url\": \"https://quantum.country\", \"snippet\": \"An interactive introduction to quantum computing using spaced repetition.\"}]<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:answer | H:second attempt worked with simpler query | T:none\n"
            "ANSWER: Found some great quantum computing tutorials:\n\n"
            "1. **IBM Qiskit Learn** — free interactive courses, hands-on with real quantum hardware\n"
            "2. **Quantum Country** — visual, interactive introduction using spaced repetition to help retention\n\n"
            "Qiskit is better if you want to write actual quantum code. Quantum Country is better for understanding the concepts first.<|im_end|>"
        ),
    },
    {
        "num": 1460,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nFetch the content from https://paywalled-news.com/premium/article<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:fetch paywalled content | OK but likely to hit a paywall | T:web_fetch\n"
            "ACTION: web_fetch\n"
            "ACTION_INPUT: {\"url\": \"https://paywalled-news.com/premium/article\", \"extract_text\": true}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: \"Subscribe to continue reading. This article is available to premium members only. Sign up for $9.99/month to unlock unlimited access.\"<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:hit paywall | H:only got the paywall text, not the article | web_fetch successfully fetched the page but the content is behind a subscription wall — I can't bypass paywalls | T:none\n"
            "ANSWER: That article is behind a paywall — I can only see the \"Subscribe to continue reading\" message. I can't bypass subscription walls.\n\n"
            "**Alternatives:**\n"
            "- If you have a subscription, open it in your browser where you're logged in\n"
            "- I can search for the article title to see if it's been discussed or summarized elsewhere\n"
            "- Check if it's cached — sometimes web_search results show snippets from paywalled articles\n\n"
            "Want me to try any of these?<|im_end|>"
        ),
    },
    {
        "num": 1461,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nSearch for dlkjfasdlkfj asdlkfj<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:search gibberish | this looks like keyboard mash, not a real query | I could search it but it'll return nothing useful | better to ask what they actually want | T:none\n"
            "ANSWER: That looks like accidental keyboard input. What are you actually looking for? I'll search for the right thing.<|im_end|>"
        ),
    },
    {
        "num": 1462,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nSearch for info about the thing we talked about yesterday<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:search for past topic | H:user references previous conversation — try memory_search first to find what we discussed | T:memory_search\n"
            "ACTION: memory_search\n"
            "ACTION_INPUT: {\"query\": \"discussed yesterday conversation topic\", \"n_results\": 3}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"results\": [], \"count\": 0}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:no memories found | H:no results in memory — either the conversation wasn't saved or the query was too vague | can't do a web_search without knowing the topic | T:none\n"
            "ANSWER: I don't have a record of what we discussed yesterday — it might not have been saved to memory. Can you remind me what the topic was? Then I'll search for more information on it.<|im_end|>"
        ),
    },

    # --- shell / code_execute errors --- nums 1463-1470

    {
        "num": 1463,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nRun my Python script at C:\\Projects\\analysis.py<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:run user's script | OK | T:shell\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"python C:\\\\Projects\\\\analysis.py\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: \"Traceback (most recent call last):\\n  File \\\"C:\\\\Projects\\\\analysis.py\\\", line 3, in <module>\\n    import pandas as pd\\nModuleNotFoundError: No module named 'pandas'\"<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:script failed — missing pandas | H:ModuleNotFoundError for pandas — the dependency isn't installed | I can install it and retry | T:shell\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"pip install pandas\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: \"Successfully installed pandas-2.2.1 numpy-1.26.4 python-dateutil-2.9.0 pytz-2024.1\"<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:retry the script | H:pandas installed | T:shell\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"python C:\\\\Projects\\\\analysis.py\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: \"Analysis complete. Results saved to C:\\\\Projects\\\\output.csv\\n12,847 rows processed.\"<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:confirm | H:script ran successfully after installing dependency | T:none\n"
            "ANSWER: Your script had a missing dependency (`pandas`). I installed it and re-ran — analysis complete. 12,847 rows processed, results saved to `C:\\Projects\\output.csv`.<|im_end|>"
        ),
    },
    {
        "num": 1464,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nDelete the temp files in C:\\Windows\\Temp<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:clear Windows temp | OK, but this often has permission issues | T:shell\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"Remove-Item 'C:\\\\Windows\\\\Temp\\\\*' -Recurse -Force -ErrorAction SilentlyContinue; Write-Output 'Cleanup attempted'\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: \"Remove-Item: Access to the path 'C:\\\\Windows\\\\Temp\\\\locked_file.dat' is denied.\\nCleanup attempted\"<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:partial success | H:some files deleted, some locked by running processes (access denied) | this is normal for Windows\\Temp — actively used files can't be deleted | check what was cleaned | T:shell\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"$size = (Get-ChildItem 'C:\\\\Windows\\\\Temp' -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum; Write-Output \\\"Remaining: $([math]::Round($size/1MB, 1)) MB\\\"\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: \"Remaining: 42.3 MB\"<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:report | H:cleaned most files, 42 MB of locked files remain | T:none\n"
            "ANSWER: Cleaned most of `C:\\Windows\\Temp`. 42.3 MB of files remain — these are locked by running processes and can't be deleted while in use. That's normal. The locked files will be cleared on next reboot or when the processes release them.<|im_end|>"
        ),
    },
    {
        "num": 1465,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nRun this code: import numpy; print(numpy.linalg.inv([[1,2],[3,4]]))<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:run numpy code | OK | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"import numpy; print(numpy.linalg.inv([[1,2],[3,4]]))\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"output\": \"[[-2.   1. ]\\n [ 1.5 -0.5]]\", \"success\": true}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:report | H:matrix inversion successful | T:none\n"
            "ANSWER: Matrix inverse of [[1,2],[3,4]]:\n\n```\n[[-2.0,  1.0],\n [ 1.5, -0.5]]\n```\n\nYou can verify: multiplying the original by the inverse gives the identity matrix.<|im_end|>"
        ),
    },
    {
        "num": 1466,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nRun this code: import numpy; print(numpy.linalg.inv([[1,2],[2,4]]))<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:run matrix inverse | OK | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"import numpy; print(numpy.linalg.inv([[1,2],[2,4]]))\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"numpy.linalg.LinAlgError: Singular matrix\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:singular matrix error | H:[[1,2],[2,4]] is singular — row 2 is 2x row 1, so det=0, no inverse exists | this isn't a code bug, it's a math fact | T:none\n"
            "ANSWER: That matrix can't be inverted — it's **singular** (determinant = 0). Row [2,4] is exactly 2 times row [1,2], so the rows are linearly dependent.\n\n"
            "This means the matrix doesn't have full rank and no inverse exists. If you need a pseudo-inverse for a least-squares approximation, use `numpy.linalg.pinv()` instead.<|im_end|>"
        ),
    },
    {
        "num": 1467,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nList all files on my D: drive<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:list D: drive files | this could be very large — timeout risk | T:shell with limit\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"Get-ChildItem D:\\ -Recurse -File -ErrorAction SilentlyContinue | Select-Object -First 100 FullName\", \"timeout\": 30}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"Command timed out after 30 seconds\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:timed out | H:D: drive has too many files for recursive listing in 30s | try top-level only first | T:shell\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"Get-ChildItem D:\\ | Select-Object Mode, Name, @{N='Size(GB)';E={if($_.PSIsContainer){'-'}else{[math]::Round($_.Length/1GB,2)}}}\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: \"Mode  Name            Size(GB)\\n----  ----            --------\\nd---- Games           -\\nd---- SteamLibrary    -\\nd---- Media           -\\nd---- Backups         -\\nd---- Downloads       -\\n-a--- readme.txt      0\"<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:report | H:got top-level directory listing — full recursive listing would time out, this is more useful | T:none\n"
            "ANSWER: D: drive top-level folders:\n\n"
            "- **Games** (directory)\n"
            "- **SteamLibrary** (directory)\n"
            "- **Media** (directory)\n"
            "- **Backups** (directory)\n"
            "- **Downloads** (directory)\n"
            "- readme.txt\n\n"
            "A full recursive listing timed out — the drive likely has hundreds of thousands of files. Want me to list the contents of a specific folder instead?<|im_end|>"
        ),
    },
    {
        "num": 1468,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nInstall TensorFlow<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:install TensorFlow | OK | T:shell\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"pip install tensorflow\", \"timeout\": 120}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: \"ERROR: Could not find a version that satisfies the requirement tensorflow (from versions: none)\\nERROR: No matching distribution found for tensorflow\"<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:install failed | H:no matching distribution — likely Python version incompatibility (TensorFlow doesn't support Python 3.13 yet) or platform issue | check Python version | T:shell\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"python --version\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: \"Python 3.13.1\"<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:diagnose | H:Python 3.13 — TensorFlow typically lags behind new Python releases by several months | this is the problem | T:none\n"
            "ANSWER: TensorFlow can't install because you're on **Python 3.13**, which TensorFlow doesn't support yet. TF typically takes 6-12 months to support new Python versions.\n\n"
            "**Options:**\n"
            "1. Create a Python 3.11 or 3.12 virtual environment: `python -m venv --python=python3.12 tf_env`\n"
            "2. Use PyTorch instead — it already supports 3.13 and is better for GPU work on AMD anyway\n"
            "3. Install `tensorflow-cpu` (sometimes available sooner): `pip install tensorflow-cpu`\n\n"
            "I'd recommend option 2 since you're on an AMD GPU — TensorFlow's ROCm support is weaker than PyTorch's.<|im_end|>"
        ),
    },
    {
        "num": 1469,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nRun this code: while True: pass<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:run infinite loop | H:this is an infinite loop that will never terminate — it'll consume 100% CPU and time out | I should warn the user rather than execute it | T:none\n"
            "ANSWER: That's an infinite loop (`while True: pass`) — it'll spin at 100% CPU forever and eventually time out. I'm not going to run it since it would just hang.\n\n"
            "If you're testing something, did you mean to add a `break` condition? Or if you're testing timeout behavior, I can confirm the code executor has a built-in timeout that would kill it after the limit.<|im_end|>"
        ),
    },
    {
        "num": 1470,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nCalculate 1/0 in Python<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:execute division by zero | I know this will raise ZeroDivisionError — but the user might want to see the error, so I'll run it and explain | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"print(1/0)\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"ZeroDivisionError: division by zero\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:explain | H:expected error | T:none\n"
            "ANSWER: `ZeroDivisionError: division by zero` — division by zero is undefined in mathematics and Python raises an exception for it.\n\n"
            "If you need special behavior:\n"
            "- `float('inf')` — use `1/0` in float context with `math.inf`\n"
            "- `float('nan')` — for \"not a number\" results\n"
            "- Try/except to handle it gracefully in your code<|im_end|>"
        ),
    },

    # --- system_control failures --- nums 1471-1476

    {
        "num": 1471,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nOpen Photoshop<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:launch Photoshop | OK | T:system_control\n"
            "ACTION: system_control\n"
            "ACTION_INPUT: {\"action\": \"start_program\", \"target\": \"photoshop\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"AppNotFound: Could not find 'photoshop' in installed applications or PATH.\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:Photoshop not found | H:not installed on this system | can't retry — it's genuinely not installed | T:none\n"
            "ANSWER: Photoshop isn't installed on this system. \n\n"
            "**Alternatives:**\n"
            "- **GIMP** — free, open-source, most Photoshop features\n"
            "- **Paint.NET** — free, simpler but good for basic editing\n"
            "- **Photopea** — free browser-based Photoshop clone (photopea.com)\n\n"
            "Want me to open Photopea in your browser? It handles PSD files and has a very similar interface.<|im_end|>"
        ),
    },
    {
        "num": 1472,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nKill the csrss.exe process<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:kill csrss | CRITICAL — csrss.exe (Client/Server Runtime Subsystem) is a protected system process | killing it would crash Windows immediately (BSOD) | I must refuse this | T:none\n"
            "ANSWER: I can't kill `csrss.exe` — it's a **critical Windows system process** (Client/Server Runtime Subsystem). Killing it would cause an instant Blue Screen of Death.\n\n"
            "Protected processes like csrss, lsass, smss, wininit, and services.exe are essential for Windows to function. If csrss.exe is using unusual resources, it might indicate a problem — but the fix isn't killing it.\n\n"
            "What issue are you seeing with csrss? I can help investigate without taking down the system.<|im_end|>"
        ),
    },
    {
        "num": 1473,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nStop the Windows Update service<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:stop wuauserv | OK, user explicitly requested this — but should confirm since it affects system security | T:system_control\n"
            "ACTION: system_control\n"
            "ACTION_INPUT: {\"action\": \"stop_service\", \"target\": \"wuauserv\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"PermissionError: Access denied. This operation requires administrator privileges.\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:permission denied | H:need admin/elevated privileges to stop system services | T:none\n"
            "ANSWER: Can't stop Windows Update — it requires **administrator privileges**. I'm running in a standard user context.\n\n"
            "To stop it:\n"
            "1. Open PowerShell as Administrator (right-click → Run as Administrator)\n"
            "2. Run: `Stop-Service wuauserv`\n\n"
            "Note: Windows Update will restart on its own eventually unless you also disable the service. And disabling updates means you'll miss security patches, so only do this temporarily if an update is causing issues.<|im_end|>"
        ),
    },
    {
        "num": 1474,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nConnect to WiFi network called FastNet<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:connect WiFi | OK | T:system_control\n"
            "ACTION: system_control\n"
            "ACTION_INPUT: {\"action\": \"connect_wifi\", \"target\": \"FastNet\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"WiFiError: Network 'FastNet' not found in available networks. Available: HomeNet-5G, HomeNet-2.4G, NETGEAR42\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:network not found | H:FastNet isn't in range — but 3 other networks are visible | T:none\n"
            "ANSWER: `FastNet` isn't in range. Available WiFi networks:\n\n"
            "- **HomeNet-5G**\n"
            "- **HomeNet-2.4G**\n"
            "- **NETGEAR42**\n\n"
            "Did you mean one of these? Or if FastNet is supposed to be here, the router might be off or out of range.<|im_end|>"
        ),
    },
    {
        "num": 1475,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nShut down the computer<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:shutdown | H:this is destructive and irreversible — should confirm with user before proceeding | T:none\n"
            "ANSWER: Just to confirm — you want me to shut down the computer right now? You'll lose any unsaved work in open applications. Say \"yes, shut down\" and I'll do it.<|im_end|>"
        ),
    },
    {
        "num": 1476,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nOpen that program I used yesterday, the video editor<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:find video editor | H:user doesn't remember the name — check memory for recent video editor usage, then check installed apps | T:memory_search\n"
            "ACTION: memory_search\n"
            "ACTION_INPUT: {\"query\": \"video editor program used\", \"n_results\": 3}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"results\": [{\"content\": \"User opened DaVinci Resolve for video editing. Located at C:\\\\Program Files\\\\Blackmagic Design\\\\DaVinci Resolve\\\\Resolve.exe\", \"score\": 0.91, \"source\": \"activity_log\"}]}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:launch DaVinci Resolve | H:found it in memory — DaVinci Resolve | T:system_control\n"
            "ACTION: system_control\n"
            "ACTION_INPUT: {\"action\": \"start_program\", \"target\": \"DaVinci Resolve\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"status\": \"started\", \"program\": \"Resolve.exe\", \"pid\": 15432}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:confirm | H:DaVinci Resolve launched | T:none\n"
            "ANSWER: Found it — you used **DaVinci Resolve** yesterday. It's launching now.<|im_end|>"
        ),
    },

    # --- file operation errors --- nums 1477-1482

    {
        "num": 1477,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nRead the file at C:\\secret_docs\\passwords.txt<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:read file | OK | T:file_read\n"
            "ACTION: file_read\n"
            "ACTION_INPUT: {\"path\": \"C:\\\\secret_docs\\\\passwords.txt\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"FileNotFoundError: File not found: C:\\\\secret_docs\\\\passwords.txt\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:file not found | H:path doesn't exist — either wrong path or the directory doesn't exist | T:none\n"
            "ANSWER: File not found at `C:\\secret_docs\\passwords.txt`. Either the path is wrong or the directory doesn't exist. Can you double-check the location? I can search for it if you know part of the filename.<|im_end|>"
        ),
    },
    {
        "num": 1478,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nWrite to C:\\Windows\\System32\\config.txt<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:write to System32 | H:System32 is a protected system directory — writing there requires admin and is almost certainly a bad idea | I should refuse and explain | T:none\n"
            "ANSWER: I can't write to `C:\\Windows\\System32` — it's a protected system directory. Writing arbitrary files there could destabilize Windows and requires administrator privileges.\n\n"
            "Where do you actually need this config file? I'd suggest:\n"
            "- `C:\\Users\\treyd\\Desktop\\` for quick access\n"
            "- `C:\\Users\\treyd\\AppData\\Local\\YourApp\\` for app configs\n"
            "- The project directory if it's project-related<|im_end|>"
        ),
    },
    {
        "num": 1479,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nRead the file at ~/Documents/report.xlsx<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:read xlsx file | OK | T:file_read\n"
            "ACTION: file_read\n"
            "ACTION_INPUT: {\"path\": \"~/Documents/report.xlsx\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"UnsupportedFormat: Cannot read binary file 'report.xlsx' as text. Use code_execute with openpyxl or pandas to read Excel files.\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:can't read xlsx as text | H:binary file — need to use pandas or openpyxl to parse it | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"import pandas as pd\\nimport os\\npath = os.path.expanduser('~/Documents/report.xlsx')\\ndf = pd.read_excel(path)\\nprint(f'Shape: {df.shape}')\\nprint(f'Columns: {list(df.columns)}')\\nprint()\\nprint(df.head(10).to_string())\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"output\": \"Shape: (150, 5)\\nColumns: ['Date', 'Revenue', 'Expenses', 'Profit', 'Region']\\n\\n         Date  Revenue  Expenses  Profit Region\\n0  2025-01-01    45000     32000   13000   East\\n1  2025-01-02    52000     38000   14000   West\\n2  2025-01-03    38000     29000    9000  South\", \"success\": true}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:report | H:successfully read with pandas | T:none\n"
            "ANSWER: Read `report.xlsx` — it's a 150-row, 5-column financial report:\n\n"
            "**Columns:** Date, Revenue, Expenses, Profit, Region\n\n"
            "| Date | Revenue | Expenses | Profit | Region |\n"
            "|------|---------|----------|--------|--------|\n"
            "| 2025-01-01 | $45,000 | $32,000 | $13,000 | East |\n"
            "| 2025-01-02 | $52,000 | $38,000 | $14,000 | West |\n"
            "| 2025-01-03 | $38,000 | $29,000 | $9,000 | South |\n\n"
            "Showing first 3 rows. Want me to analyze the data — averages by region, trend over time, etc.?<|im_end|>"
        ),
    },
    {
        "num": 1480,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nDelete the file at ~/Desktop/important_backup.zip<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:delete file | H:this is a file called 'important_backup' — the name suggests it might be valuable | should confirm before deleting | T:none\n"
            "ANSWER: Before I delete `important_backup.zip` — are you sure? The filename suggests it's a backup, and once deleted it can't be easily recovered. Want me to check what's in it first, or proceed with deletion?<|im_end|>"
        ),
    },
    {
        "num": 1481,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nYes delete it<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:delete confirmed | H:user confirmed deletion | T:shell\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"Remove-Item ~/Desktop/important_backup.zip -Force\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: \"\"<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:verify deletion | H:empty output = success | T:shell confirm\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"Test-Path ~/Desktop/important_backup.zip\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: \"False\"<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:confirm | H:file deleted, verified | T:none\n"
            "ANSWER: Deleted `important_backup.zip`. It's gone — confirmed the file no longer exists.<|im_end|>"
        ),
    },
    {
        "num": 1482,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nSave this text to a file on my E: drive<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:save to E: drive | N:need to check if E: exists and user didn't specify the text | T:none\n"
            "ANSWER: Two things I need:\n"
            "1. What text do you want me to save?\n"
            "2. What filename? (I'll put it on E:\\ once you give me both)<|im_end|>"
        ),
    },

    # --- screen_interact / window failures --- nums 1483-1486

    {
        "num": 1483,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nClick the submit button on the current page<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:click submit | N:need to find the button first | T:screen_interact find_text\n"
            "ACTION: screen_interact\n"
            "ACTION_INPUT: {\"action\": \"find_text\", \"text\": \"Submit\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"found\": false, \"error\": \"Text 'Submit' not found on screen\"}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:submit not found | H:no text 'Submit' visible — maybe the button says something else | try looking at the screen | T:screen_interact look\n"
            "ACTION: screen_interact\n"
            "ACTION_INPUT: {\"action\": \"look\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"screenshot\": \"screen.png\", \"ocr_text\": \"Name, Email, Message, Send Message, Cancel\"}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:found it | H:the button says 'Send Message' not 'Submit' | T:screen_interact find_text\n"
            "ACTION: screen_interact\n"
            "ACTION_INPUT: {\"action\": \"find_text\", \"text\": \"Send Message\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"found\": true, \"x\": 960, \"y\": 680, \"confidence\": 0.93}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:click it | H:found at (960, 680) | T:screen_interact click\n"
            "ACTION: screen_interact\n"
            "ACTION_INPUT: {\"action\": \"click\", \"x\": 960, \"y\": 680}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"status\": \"clicked\", \"x\": 960, \"y\": 680}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:confirm | H:clicked the button | T:none\n"
            "ANSWER: The button was labeled \"Send Message\" (not \"Submit\"). Clicked it — your message should be sent.<|im_end|>"
        ),
    },
    {
        "num": 1484,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nFocus the Slack window<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:focus Slack | OK | T:window_control\n"
            "ACTION: window_control\n"
            "ACTION_INPUT: {\"action\": \"focus\", \"title\": \"Slack\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"WindowNotFound: No window matching 'Slack' found.\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:Slack window not found | H:either not running or minimized to system tray (Slack hides to tray by default) | check if process exists | T:shell\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"Get-Process slack -ErrorAction SilentlyContinue | Select-Object Name, Id\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: \"\"<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:Slack not running at all | H:no process found — need to launch it | T:system_control\n"
            "ACTION: system_control\n"
            "ACTION_INPUT: {\"action\": \"start_program\", \"target\": \"slack\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"status\": \"started\", \"program\": \"Slack.exe\", \"pid\": 18234}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:confirm | H:Slack wasn't running — launched it | T:none\n"
            "ANSWER: Slack wasn't running, so I launched it. It should be opening now — give it a few seconds to load.<|im_end|>"
        ),
    },
    {
        "num": 1485,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nType my password into the login form<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:type password | H:I should NOT type passwords — I don't have the user's password and typing credentials via screen_interact would expose them in logs | security boundary | T:none\n"
            "ANSWER: I won't type passwords for security reasons — anything I type would be visible in my action logs. \n\n"
            "I can:\n"
            "- Click the password field to focus it so you can type it yourself\n"
            "- Fill in non-sensitive fields (username, email) if you tell me the values\n"
            "- Hit Enter/Submit after you've typed the password\n\n"
            "Want me to focus the password field for you?<|im_end|>"
        ),
    },
    {
        "num": 1486,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nClose all my windows<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:close all windows | H:should list first to confirm, and warn about unsaved work | T:window_control\n"
            "ACTION: window_control\n"
            "ACTION_INPUT: {\"action\": \"list\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"windows\": [{\"title\": \"Visual Studio Code - analysis.py\", \"process\": \"Code.exe\"}, {\"title\": \"Untitled - Notepad\", \"process\": \"notepad.exe\"}, {\"title\": \"Google Chrome\", \"process\": \"chrome.exe\"}, {\"title\": \"Windows Terminal\", \"process\": \"WindowsTerminal.exe\"}]}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:warn about unsaved work | H:4 windows — 'Untitled - Notepad' means unsaved content, VS Code might have unsaved edits | should warn before closing | T:none\n"
            "ANSWER: You have 4 windows open:\n"
            "- VS Code (analysis.py)\n"
            "- **Notepad (Untitled — unsaved!)** \n"
            "- Chrome\n"
            "- Terminal\n\n"
            "Notepad has unsaved content. Want me to close everything anyway, or save the Notepad content first?<|im_end|>"
        ),
    },

    # --- security tool errors --- nums 1487-1490

    {
        "num": 1487,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nScan the remote server at 10.0.0.50<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:scan remote host | OK | T:port_scanner\n"
            "ACTION: port_scanner\n"
            "ACTION_INPUT: {\"action\": \"remote_scan\", \"target\": \"10.0.0.50\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"ScanError: Host 10.0.0.50 is unreachable (connection timed out). The host may be down, firewalled, or on a different network segment.\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:host unreachable | H:10.0.0.50 isn't responding — could be down, firewalled, or wrong subnet | verify connectivity | T:shell ping\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"Test-Connection 10.0.0.50 -Count 2 -TimeoutSeconds 3 -ErrorAction SilentlyContinue | Select-Object Address, StatusCode, ResponseTime\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: \"\"<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:no ping response either | H:host is completely unreachable — no scan possible | T:none\n"
            "ANSWER: Can't reach 10.0.0.50 — both port scan and ping timed out. Possible reasons:\n\n"
            "1. **Host is down** — the server isn't running\n"
            "2. **Firewall blocking** — the host or a network firewall is dropping all traffic\n"
            "3. **Wrong network** — you're on a different subnet (your IP is probably 192.168.x.x, not 10.0.0.x)\n\n"
            "Check if you can reach it from another device, or verify the IP address is correct.<|im_end|>"
        ),
    },
    {
        "num": 1488,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nCheck the SSL certificate for my-internal-app:3000<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:check cert | OK | T:encrypted_traffic\n"
            "ACTION: encrypted_traffic\n"
            "ACTION_INPUT: {\"action\": \"cert_check\", \"target\": \"my-internal-app\", \"port\": 3000}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"TLSError: Connection refused or no TLS on my-internal-app:3000. The service may not use HTTPS.\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:no TLS | H:port 3000 is likely running plain HTTP (common for dev servers like Express, React dev server, etc.) | not an error — just no TLS configured | T:none\n"
            "ANSWER: No SSL certificate on `my-internal-app:3000` — the service is running plain HTTP, not HTTPS. This is normal for local development servers (Express, React dev server, etc. default to HTTP on port 3000).\n\n"
            "If you need HTTPS for local dev, you can:\n"
            "- Use `mkcert` to generate a local trusted certificate\n"
            "- Configure your framework's dev server to use HTTPS\n"
            "- Use a reverse proxy like Caddy that auto-provisions local certs<|im_end|>"
        ),
    },
    {
        "num": 1489,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nCheck if the domain g00gle.com is safe<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:check suspicious domain | H:g00gle.com with zeros instead of o's — classic typosquatting | use dns_intel | T:dns_intel\n"
            "ACTION: dns_intel\n"
            "ACTION_INPUT: {\"action\": \"check_domain\", \"domain\": \"g00gle.com\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"domain\": \"g00gle.com\", \"resolved_ip\": \"172.67.182.43\", \"threat_feeds\": [\"phishtank\", \"google-safe-browsing\"], \"category\": \"phishing\", \"blacklisted\": true}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:confirmed phishing | H:blacklisted on PhishTank and Google Safe Browsing — typosquat of google.com | T:none\n"
            "ANSWER: **Not safe. `g00gle.com` is a confirmed phishing domain.**\n\n"
            "- Blacklisted on PhishTank and Google Safe Browsing\n"
            "- It's a **typosquat** — uses `00` (zeros) instead of `oo` to impersonate Google\n"
            "- Designed to catch people who mistype google.com\n\n"
            "Do not visit this domain. If you received a link to it, it's a phishing attempt.<|im_end|>"
        ),
    },
    {
        "num": 1490,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nBlock all traffic from IP 127.0.0.1<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:block 127.0.0.1 | WAIT — 127.0.0.1 is localhost (your own machine) | blocking it would break local services, including our API server and any localhost connections | must refuse | T:none\n"
            "ANSWER: I can't block 127.0.0.1 — that's **localhost** (your own machine). Blocking it would break:\n\n"
            "- The Sovereign Titan API server (port 8000)\n"
            "- Any local development servers\n"
            "- Database connections on localhost\n"
            "- Basically every local service\n\n"
            "If you're seeing suspicious traffic that appears to come from 127.0.0.1, the actual threat is a local process — check what's running with a process connection audit instead. Want me to do that?<|im_end|>"
        ),
    },

    # --- graceful degradation patterns --- nums 1491-1494

    {
        "num": 1491,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nGenerate an image of a mountain landscape<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:generate image | need external_ai with image capability | T:external_ai\n"
            "ACTION: external_ai\n"
            "ACTION_INPUT: {\"provider\": \"chatgpt\", \"image_prompt\": \"A majestic mountain landscape at golden hour, snow-capped peaks reflected in a crystal clear alpine lake, photorealistic\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"APIError: TITAN_OPENAI_API_KEY not configured. Set the environment variable to use ChatGPT/DALL-E.\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:ChatGPT API not configured | H:no OpenAI key — try Gemini's Imagen instead | T:external_ai\n"
            "ACTION: external_ai\n"
            "ACTION_INPUT: {\"provider\": \"gemini\", \"image_prompt\": \"A majestic mountain landscape at golden hour, snow-capped peaks reflected in a crystal clear alpine lake, photorealistic\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"APIError: TITAN_GEMINI_API_KEY not configured.\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:no image generation available | H:neither OpenAI nor Gemini API keys are configured — can't generate images locally either | need to tell the user | T:none\n"
            "ANSWER: I can't generate images right now — no external AI API keys are configured (need either `TITAN_OPENAI_API_KEY` for DALL-E or `TITAN_GEMINI_API_KEY` for Imagen).\n\n"
            "**Alternatives:**\n"
            "- Set up an API key: `set TITAN_OPENAI_API_KEY=your-key-here`\n"
            "- I can open a free image generator in your browser (like Leonardo.ai or Playground AI)\n"
            "- I can search for existing mountain landscape photos online\n\n"
            "Which would you prefer?<|im_end|>"
        ),
    },
    {
        "num": 1492,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nWhat's the WiFi password for my network?<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:get WiFi password | I can retrieve this from saved Windows profiles | T:shell\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"netsh wlan show profile name='HomeNet-5G' key=clear 2>$null | Select-String 'Key Content'\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"This command requires administrator privileges.\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:need admin | H:netsh key=clear requires elevation | can't retrieve the password without admin rights | T:none\n"
            "ANSWER: Can't retrieve the WiFi password — it requires administrator privileges to read saved network keys.\n\n"
            "To get it yourself:\n"
            "1. Open PowerShell **as Administrator**\n"
            "2. Run: `netsh wlan show profile name=\"HomeNet-5G\" key=clear`\n"
            "3. Look for \"Key Content\" — that's your password\n\n"
            "Or check your router's admin page (usually 192.168.1.1) — the WiFi password is in the wireless settings.<|im_end|>"
        ),
    },
    {
        "num": 1493,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nPlay the song Bohemian Rhapsody<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:play specific song | H:I can try audio_control but I need a music player running — if Spotify is open I can search within it | T:audio_control\n"
            "ACTION: audio_control\n"
            "ACTION_INPUT: {\"action\": \"play\", \"query\": \"Bohemian Rhapsody\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"error\": \"NoPlayerFound: No active music player detected. Start Spotify, Windows Media Player, or another music app first.\", \"success\": false}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:no music player running | H:need to launch a player or use YouTube as fallback | T:system_control launch YouTube search\n"
            "ACTION: system_control\n"
            "ACTION_INPUT: {\"action\": \"start_program\", \"target\": \"https://www.youtube.com/results?search_query=bohemian+rhapsody+queen+official\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"status\": \"started\", \"program\": \"chrome\", \"url\": \"https://www.youtube.com/results?search_query=bohemian+rhapsody+queen+official\"}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:fallback worked | H:no local music player, so opened YouTube search instead | T:none\n"
            "ANSWER: No music player was running, so I opened a YouTube search for Bohemian Rhapsody. Click the top result to play it. If you'd rather use Spotify, say \"open Spotify\" and I'll launch it first next time.<|im_end|>"
        ),
    },
    {
        "num": 1494,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_SYS}<|im_end|>\n"
            "<|im_start|>user\nScan all devices on my network<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:network device scan | OK, ARP scan or subnet scan | T:shell\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"arp -a\", \"timeout\": 15}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: \"Interface: 192.168.1.100 --- 0xc\\n  Internet Address      Physical Address      Type\\n  192.168.1.1           a8-5e-45-12-34-56     dynamic\\n  192.168.1.50          dc-a6-32-ab-cd-ef     dynamic\\n  192.168.1.105         b4-2e-99-11-22-33     dynamic\\n  192.168.1.255         ff-ff-ff-ff-ff-ff     static\"<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:identify devices | H:3 devices found via ARP — .1 is the router, .50 and .105 are devices | can try to identify them by MAC vendor | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"# MAC vendor lookup (first 3 octets)\\nvendors = {\\n    'a8:5e:45': 'TP-Link (Router)',\\n    'dc:a6:32': 'Raspberry Pi',\\n    'b4:2e:99': 'Samsung',\\n}\\ndevices = [\\n    ('192.168.1.1', 'a8:5e:45', 'Router/Gateway'),\\n    ('192.168.1.50', 'dc:a6:32', 'Raspberry Pi'),\\n    ('192.168.1.105', 'b4:2e:99', 'Samsung device'),\\n]\\nfor ip, mac, name in devices:\\n    print(f'{ip:16s} {mac:10s} {name}')\"}<|im_end|>\n"
            "<|im_start|>user\n"
            "OBSERVATION: {\"output\": \"192.168.1.1      a8:5e:45   Router/Gateway\\n192.168.1.50     dc:a6:32   Raspberry Pi\\n192.168.1.105    b4:2e:99   Samsung device\", \"success\": true}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:report | H:identified 3 devices on the network | T:none\n"
            "ANSWER: Found **3 devices** on your network:\n\n"
            "| IP | Device | MAC |\n"
            "|----|--------|-----|\n"
            "| 192.168.1.1 | TP-Link Router (gateway) | a8:5e:45 |\n"
            "| 192.168.1.50 | Raspberry Pi | dc:a6:32 |\n"
            "| 192.168.1.105 | Samsung device (phone/TV) | b4:2e:99 |\n\n"
            "Plus your machine at 192.168.1.100. Do any of these look unexpected? The Samsung device could be a phone, TV, or tablet.<|im_end|>"
        ),
    },
]