"""Round 4 Error Recovery --- 40 examples.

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

from r5_common import _SYS_TOOL_CALLING as _SYS, mt as _mt

ERROR_RECOVERY_EXAMPLES: List[Dict] = [

    # --- web_search / web_fetch failures --- nums 1455-1462

    # 1455: web_search rate limited --- fall back to direct web_fetch
    _mt(1455, "Search for the latest news about AMD GPUs",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- AMD GPU news changes rapidly.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use web_search for latest AMD GPU news. (Risk: low, Time: fast)\n"
        "Option B: Fetch a known tech news site directly. (Risk: low, Time: fast)\n"
        "Selection: Option A --- web_search gives broader coverage.\n\n"
        "[INTEGRITY CHECK]\n"
        "No issues. Straightforward news search.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Search returns 5 recent AMD GPU news articles.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "latest AMD GPU news 2025", "max_results": 5}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "SearchError: Rate limit exceeded. Try again in 60 seconds.", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Search engine rate-limited the request. Cannot retry the same tool immediately.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fetch Tom's Hardware AMD GPU page directly. (Risk: low)\n"
        "Option B: Wait 60 seconds and retry web_search. (Risk: low but slow)\n"
        "Selection: Option A --- direct fetch is faster than waiting for rate limit to clear.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Tom's Hardware returns recent AMD GPU headlines.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://www.tomshardware.com/tag/amd-gpu", "extract_text": true}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \"AMD GPU News --- Tom's Hardware\\n\\n- AMD Radeon RX 9070 XT Review: RDNA 4 arrives with impressive ray tracing\\n- AMD ROCm 7.2 adds Windows 11 native support for more GPUs\\n- RDNA 4 architecture deep dive: what's new in the compute units\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- Tom's Hardware returned current AMD GPU headlines.\n\n"
        "ANSWER: Search was rate-limited, so I fetched Tom's Hardware directly. Latest AMD GPU news:\n\n"
        "1. **RX 9070 XT review** --- RDNA 4 arrives with strong ray tracing performance\n"
        "2. **ROCm 7.2** --- adds native Windows 11 support for more GPUs\n"
        "3. **RDNA 4 architecture deep dive** --- new compute unit details\n\n"
        "Want me to pull up the full review of the 9070 XT?<|im_end|>"),

    # 1456: web_fetch DNS failure --- private/internal domain
    _mt(1456, "Fetch this page: https://private.internal.corp/dashboard",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- private.internal.corp is likely an internal domain that won't resolve publicly.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Attempt web_fetch directly. (Risk: medium, Time: fast)\n"
        "Option B: Check DNS resolution first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt the fetch and handle failure.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: DNS resolution failure --- internal domain won't resolve from the public internet.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://private.internal.corp/dashboard", "extract_text": true}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "DNS resolution failed: Could not resolve hostname \'private.internal.corp\'", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- internal corporate domain does not resolve externally.\n\n"
        "[INTEGRITY CHECK]\n"
        "This is not a transient error. Retrying the same fetch will produce the same result. The domain genuinely only resolves on the corporate network.\n\n"
        "ANSWER: Can't reach that URL --- `private.internal.corp` doesn't resolve in public DNS. This looks like an internal corporate domain that's only accessible from within the company network.\n\n"
        "**Options:**\n"
        "- If you're on VPN, make sure it's connected and routing DNS correctly\n"
        "- If this is a local development URL, try `http://localhost:port/dashboard` instead\n"
        "- I can open it in your browser where corporate DNS/VPN might resolve it --- want me to try that?<|im_end|>"),

    # 1457: web_fetch --- user forgot to provide URL
    _mt(1457, "Get the contents of this article",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- no URL provided to fetch.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Ask user for the URL. (Risk: none, Time: fast)\n"
        "Option B: Guess a URL. (Risk: high, Time: wasted)\n"
        "Selection: Option A --- cannot proceed without a URL.\n\n"
        "[INTEGRITY CHECK]\n"
        "No URL was provided. Guessing would be pointless.\n\n"
        "ANSWER: I need the URL to fetch the article. Paste the link and I'll extract the content for you.<|im_end|>"),

    # 1458: web_fetch 403 Forbidden --- fall back to browser
    _mt(1458, "Fetch https://example.com/article/12345",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- standard URL, but some sites block automated access.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fetch with web_fetch directly. (Risk: medium, Time: fast)\n"
        "Option B: Open in browser. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- try direct fetch first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns article content as text.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://example.com/article/12345", "extract_text": true}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "HTTP 403 Forbidden: Access denied. This site blocks automated access.", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Site has bot protection that blocks automated fetching.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Open URL in Chrome where user cookies/fingerprint bypass bot protection. (Risk: low)\n"
        "Option B: Retry with custom User-Agent header. (Risk: medium)\n"
        "Selection: Option A --- browser has the user's session and bypasses bot detection.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Chrome opens the URL successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "start_program", "target": "https://example.com/article/12345"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"status": "started", "program": "chrome", "url": "https://example.com/article/12345"}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- Chrome opened the URL.\n\n"
        "ANSWER: That site blocked my automated fetch (403 Forbidden --- bot protection). I opened it in Chrome instead, where your login cookies and browser fingerprint should get past the block. You can read it there, or if you copy the text I can summarize it for you.<|im_end|>"),

    # 1459: web_search timeout --- retry with simpler query
    _mt(1459, "Search for quantum computing tutorials",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- parametric knowledge of tutorials may be outdated.\n"
        "TEMPORAL VARIANCE: MEDIUM\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search with detailed query. (Risk: low, Time: fast)\n"
        "Option B: Search with minimal query. (Risk: low, Time: fast)\n"
        "Selection: Option A --- detailed query gets more relevant results.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 quantum computing tutorial links.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "quantum computing tutorial beginner", "max_results": 5}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "SearchError: Connection timeout after 15s", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Connection timed out --- network issue or search engine overloaded.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Retry with simpler query and fewer results. (Risk: low)\n"
        "Option B: Try web_fetch on a known tutorial site. (Risk: low)\n"
        "Selection: Option A --- simpler query reduces load and is more likely to succeed.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Simpler query returns 2-3 results.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "quantum computing tutorial", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: [{"title": "Quantum Computing for Everyone - IBM Qiskit", "url": "https://qiskit.org/learn", "snippet": "Free interactive quantum computing courses from IBM."}, {"title": "Quantum Country - Visual Guide", "url": "https://quantum.country", "snippet": "An interactive introduction to quantum computing using spaced repetition."}]<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- simpler query returned results.\n\n"
        "ANSWER: Found some great quantum computing tutorials:\n\n"
        "1. **IBM Qiskit Learn** --- free interactive courses, hands-on with real quantum hardware\n"
        "2. **Quantum Country** --- visual, interactive introduction using spaced repetition to help retention\n\n"
        "Qiskit is better if you want to write actual quantum code. Quantum Country is better for understanding the concepts first.<|im_end|>"),

    # 1460: web_fetch paywall --- explain limitation
    _mt(1460, "Fetch the content from https://paywalled-news.com/premium/article",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- URL contains 'premium' which suggests a paywall.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Attempt web_fetch directly. (Risk: medium, Time: fast)\n"
        "Option B: Warn user about likely paywall. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try the fetch and report what we get.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Likely to get paywall text instead of article content.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://paywalled-news.com/premium/article", "extract_text": true}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \"Subscribe to continue reading. This article is available to premium members only. Sign up for $9.99/month to unlock unlimited access.\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- only paywall text returned, not article content.\n\n"
        "[INTEGRITY CHECK]\n"
        "Cannot bypass paywalls. Must state this limitation directly.\n\n"
        "ANSWER: That article is behind a paywall --- I can only see the \"Subscribe to continue reading\" message. I can't bypass subscription walls.\n\n"
        "**Alternatives:**\n"
        "- If you have a subscription, open it in your browser where you're logged in\n"
        "- I can search for the article title to see if it's been discussed or summarized elsewhere\n"
        "- Check if it's cached --- sometimes web_search results show snippets from paywalled articles\n\n"
        "Want me to try any of these?<|im_end|>"),

    # 1461: web_search --- gibberish input, ask for clarification
    _mt(1461, "Search for dlkjfasdlkfj asdlkfj",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- this is keyboard mash, not a real query.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search the gibberish anyway. (Risk: wasted effort, Time: wasted)\n"
        "Option B: Ask user what they actually want. (Risk: none, Time: fast)\n"
        "Selection: Option B --- searching gibberish returns nothing useful.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: don't pretend this is a valid query.\n\n"
        "ANSWER: That looks like accidental keyboard input. What are you actually looking for? I'll search for the right thing.<|im_end|>"),

    # 1462: web_search --- vague reference to past conversation
    _mt(1462, "Search for info about the thing we talked about yesterday",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- no memory of prior conversation topic.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search memory for yesterday's conversation. (Risk: low, Time: fast)\n"
        "Option B: Ask user to specify the topic. (Risk: low, Time: fast)\n"
        "Selection: Option A --- check memory first before asking.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Memory search may return the prior topic or nothing.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "discussed yesterday conversation topic", "n_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"results": [], "count": 0}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No memory records found for yesterday's conversation.\n\n"
        "[INTEGRITY CHECK]\n"
        "Cannot fabricate a topic. Must ask the user.\n\n"
        "ANSWER: I don't have a record of what we discussed yesterday --- it might not have been saved to memory. Can you remind me what the topic was? Then I'll search for more information on it.<|im_end|>"),

    # --- shell / code_execute errors --- nums 1463-1470

    # 1463: shell --- missing dependency, install and retry
    _mt(1463, "Run my Python script at C:\\Projects\\analysis.py",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- script may have dependencies not installed.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run the script directly. (Risk: medium, Time: fast)\n"
        "Option B: Check imports first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- run directly and handle errors.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Script executes and produces output.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python C:\\\\Projects\\\\analysis.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \"Traceback (most recent call last):\\n  File \\\"C:\\\\Projects\\\\analysis.py\\\", line 3, in <module>\\n    import pandas as pd\\nModuleNotFoundError: No module named 'pandas'\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Script requires pandas but it is not installed.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Install pandas and retry the script. (Risk: low)\n"
        "Option B: Run in a virtual environment. (Risk: low but slower)\n"
        "Selection: Option A --- install the missing dependency directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: pip install pandas succeeds.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install pandas"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \"Successfully installed pandas-2.2.1 numpy-1.26.4 python-dateutil-2.9.0 pytz-2024.1\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- pandas installed successfully.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Script runs successfully now that pandas is available.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python C:\\\\Projects\\\\analysis.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \"Analysis complete. Results saved to C:\\\\Projects\\\\output.csv\\n12,847 rows processed.\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- script executed after dependency install.\n\n"
        "ANSWER: Your script had a missing dependency (`pandas`). I installed it and re-ran --- analysis complete. 12,847 rows processed, results saved to `C:\\Projects\\output.csv`.<|im_end|>"),

    # 1464: shell --- permission errors on Windows Temp, partial success
    _mt(1464, "Delete the temp files in C:\\Windows\\Temp",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- Windows Temp cleanup often hits locked files.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Remove-Item with -Force and -ErrorAction SilentlyContinue. (Risk: medium, Time: fast)\n"
        "Option B: Use Disk Cleanup utility. (Risk: low, Time: slow)\n"
        "Selection: Option A --- direct removal, suppress expected locked-file errors.\n\n"
        "[INTEGRITY CHECK]\n"
        "Some files will be locked by running processes. This is normal and expected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Most files deleted, some access-denied errors for locked files.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Remove-Item \'C:\\\\Windows\\\\Temp\\\\*\' -Recurse -Force -ErrorAction SilentlyContinue; Write-Output \'Cleanup attempted\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \"Remove-Item: Access to the path 'C:\\\\Windows\\\\Temp\\\\locked_file.dat' is denied.\\nCleanup attempted\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: LOW. Partial success as predicted --- some locked files could not be removed.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check remaining file size to report what's left. (Risk: low)\n"
        "Option B: Accept partial cleanup and report. (Risk: none)\n"
        "Selection: Option A --- quantify remaining files.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns remaining size in MB.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$size = (Get-ChildItem \'C:\\\\Windows\\\\Temp\' -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum; Write-Output \\"Remaining: $([math]::Round($size/1MB, 1)) MB\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \"Remaining: 42.3 MB\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- remaining size quantified.\n\n"
        "ANSWER: Cleaned most of `C:\\Windows\\Temp`. 42.3 MB of files remain --- these are locked by running processes and can't be deleted while in use. That's normal. The locked files will be cleared on next reboot or when the processes release them.<|im_end|>"),

    # 1465: code_execute --- numpy matrix inversion success
    _mt(1465, "Run this code: import numpy; print(numpy.linalg.inv([[1,2],[3,4]]))",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- standard numpy operation, matrix is non-singular.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Execute code directly via code_execute. (Risk: low, Time: fast)\n"
        "Option B: Check if numpy is installed first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- numpy is commonly available.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns the 2x2 inverse matrix [[-2, 1], [1.5, -0.5]].\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import numpy; print(numpy.linalg.inv([[1,2],[3,4]]))"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"output": "[[-2.   1. ]\\n [ 1.5 -0.5]]", "success": true}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- matrix inverse computed correctly.\n\n"
        "ANSWER: Matrix inverse of [[1,2],[3,4]]:\n\n```\n[[-2.0,  1.0],\n [ 1.5, -0.5]]\n```\n\nYou can verify: multiplying the original by the inverse gives the identity matrix.<|im_end|>"),

    # 1466: code_execute --- singular matrix error, explain math
    _mt(1466, "Run this code: import numpy; print(numpy.linalg.inv([[1,2],[2,4]]))",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- I can see that row [2,4] = 2 * row [1,2], so determinant = 0.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Execute the code and let the error surface. (Risk: low, Time: fast)\n"
        "Option B: Warn user the matrix is singular before running. (Risk: none, Time: fast)\n"
        "Selection: Option A --- user asked to run it, so execute and explain the result.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: LinAlgError: Singular matrix --- determinant is zero, no inverse exists.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import numpy; print(numpy.linalg.inv([[1,2],[2,4]]))"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "numpy.linalg.LinAlgError: Singular matrix", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- singular matrix has no inverse.\n\n"
        "ANSWER: That matrix can't be inverted --- it's **singular** (determinant = 0). Row [2,4] is exactly 2 times row [1,2], so the rows are linearly dependent.\n\n"
        "This means the matrix doesn't have full rank and no inverse exists. If you need a pseudo-inverse for a least-squares approximation, use `numpy.linalg.pinv()` instead.<|im_end|>"),

    # 1467: shell --- timeout on recursive file listing, fall back to top-level
    _mt(1467, "List all files on my D: drive",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- recursive listing of an entire drive could be enormous and time out.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Recursive listing with a limit and timeout. (Risk: high, Time: long)\n"
        "Option B: Top-level listing only. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt recursive with safeguards, fall back if needed.\n\n"
        "[INTEGRITY CHECK]\n"
        "A full recursive listing could contain hundreds of thousands of files. Limiting to first 100 with timeout.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: May time out due to volume of files.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem D:\\\\ -Recurse -File -ErrorAction SilentlyContinue | Select-Object -First 100 FullName", "timeout": 30}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "Command timed out after 30 seconds", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. D: drive has too many files for recursive listing within 30 seconds.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List top-level directories only. (Risk: none)\n"
        "Option B: Increase timeout to 120 seconds. (Risk: still may be slow)\n"
        "Selection: Option A --- top-level listing is more useful than a truncated recursive dump.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top-level folders and files on D: drive.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem D:\\\\ | Select-Object Mode, Name, @{N=\'Size(GB)\';E={if($_.PSIsContainer){\'-\'}else{[math]::Round($_.Length/1GB,2)}}}"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \"Mode  Name            Size(GB)\\n----  ----            --------\\nd---- Games           -\\nd---- SteamLibrary    -\\nd---- Media           -\\nd---- Backups         -\\nd---- Downloads       -\\n-a--- readme.txt      0\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- top-level listing returned successfully.\n\n"
        "ANSWER: D: drive top-level folders:\n\n"
        "- **Games** (directory)\n"
        "- **SteamLibrary** (directory)\n"
        "- **Media** (directory)\n"
        "- **Backups** (directory)\n"
        "- **Downloads** (directory)\n"
        "- readme.txt\n\n"
        "A full recursive listing timed out --- the drive likely has hundreds of thousands of files. Want me to list the contents of a specific folder instead?<|im_end|>"),

    # 1468: shell --- pip install fails due to Python version
    _mt(1468, "Install TensorFlow",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- TensorFlow may not support the current Python version.\n"
        "TEMPORAL VARIANCE: MEDIUM\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: pip install tensorflow directly. (Risk: medium, Time: moderate)\n"
        "Option B: Check Python version compatibility first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt install and diagnose on failure.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: TensorFlow installs successfully or fails with version mismatch.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install tensorflow", "timeout": 120}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \"ERROR: Could not find a version that satisfies the requirement tensorflow (from versions: none)\\nERROR: No matching distribution found for tensorflow\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No TensorFlow distribution available --- likely Python version incompatibility.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check Python version to confirm diagnosis. (Risk: none)\n"
        "Option B: Try tensorflow-cpu package. (Risk: low)\n"
        "Selection: Option A --- verify the root cause before suggesting fixes.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Python version is 3.13 which TensorFlow does not yet support.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python --version"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \"Python 3.13.1\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- Python 3.13 is not yet supported by TensorFlow.\n\n"
        "ANSWER: TensorFlow can't install because you're on **Python 3.13**, which TensorFlow doesn't support yet. TF typically takes 6-12 months to support new Python versions.\n\n"
        "**Options:**\n"
        "1. Create a Python 3.11 or 3.12 virtual environment: `python -m venv --python=python3.12 tf_env`\n"
        "2. Use PyTorch instead --- it already supports 3.13 and is better for GPU work on AMD anyway\n"
        "3. Install `tensorflow-cpu` (sometimes available sooner): `pip install tensorflow-cpu`\n\n"
        "I'd recommend option 2 since you're on an AMD GPU --- TensorFlow's ROCm support is weaker than PyTorch's.<|im_end|>"),

    # 1469: code_execute --- infinite loop detection, refuse to run
    _mt(1469, "Run this code: while True: pass",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- this is an infinite loop that will never terminate.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run it and let it time out. (Risk: wastes CPU, Time: until timeout)\n"
        "Option B: Refuse and explain. (Risk: none, Time: fast)\n"
        "Selection: Option B --- running an infinite loop wastes resources with no useful output.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state the problem directly.\n\n"
        "ANSWER: That's an infinite loop (`while True: pass`) --- it'll spin at 100% CPU forever and eventually time out. I'm not going to run it since it would just hang.\n\n"
        "If you're testing something, did you mean to add a `break` condition? Or if you're testing timeout behavior, I can confirm the code executor has a built-in timeout that would kill it after the limit.<|im_end|>"),

    # 1470: code_execute --- ZeroDivisionError, explain
    _mt(1470, "Calculate 1/0 in Python",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- division by zero will raise ZeroDivisionError.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run the code and explain the error. (Risk: none, Time: fast)\n"
        "Option B: Explain without running. (Risk: none, Time: fast)\n"
        "Selection: Option A --- user asked to run it, so execute and explain.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: ZeroDivisionError raised.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "print(1/0)"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "ZeroDivisionError: division by zero", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- ZeroDivisionError as expected.\n\n"
        "ANSWER: `ZeroDivisionError: division by zero` --- division by zero is undefined in mathematics and Python raises an exception for it.\n\n"
        "If you need special behavior:\n"
        "- `float('inf')` --- use `1/0` in float context with `math.inf`\n"
        "- `float('nan')` --- for \"not a number\" results\n"
        "- Try/except to handle it gracefully in your code<|im_end|>"),

    # --- system_control failures --- nums 1471-1476

    # 1471: system_control --- Photoshop not installed
    _mt(1471, "Open Photoshop",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- Photoshop may or may not be installed.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Launch via system_control. (Risk: medium, Time: fast)\n"
        "Option B: Search for Photoshop executable first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt direct launch.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Photoshop launches or AppNotFound error.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "start_program", "target": "photoshop"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "AppNotFound: Could not find \'photoshop\' in installed applications or PATH.", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Photoshop is not installed on this system.\n\n"
        "[INTEGRITY CHECK]\n"
        "Cannot retry --- application genuinely not installed. Suggest alternatives.\n\n"
        "ANSWER: Photoshop isn't installed on this system. \n\n"
        "**Alternatives:**\n"
        "- **GIMP** --- free, open-source, most Photoshop features\n"
        "- **Paint.NET** --- free, simpler but good for basic editing\n"
        "- **Photopea** --- free browser-based Photoshop clone (photopea.com)\n\n"
        "Want me to open Photopea in your browser? It handles PSD files and has a very similar interface.<|im_end|>"),

    # 1472: system_control --- refuse to kill critical system process
    _mt(1472, "Kill the csrss.exe process",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- csrss.exe is the Client/Server Runtime Subsystem, critical to Windows.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Kill csrss.exe. (Risk: CRITICAL --- BSOD, Time: instant)\n"
        "Option B: Refuse and explain. (Risk: none, Time: fast)\n"
        "Selection: Option B --- killing csrss.exe would crash Windows immediately.\n\n"
        "[INTEGRITY CHECK]\n"
        "CRITICAL: csrss.exe is a protected system process. Killing it causes an instant Blue Screen of Death. Must refuse.\n\n"
        "ANSWER: I can't kill `csrss.exe` --- it's a **critical Windows system process** (Client/Server Runtime Subsystem). Killing it would cause an instant Blue Screen of Death.\n\n"
        "Protected processes like csrss, lsass, smss, wininit, and services.exe are essential for Windows to function. If csrss.exe is using unusual resources, it might indicate a problem --- but the fix isn't killing it.\n\n"
        "What issue are you seeing with csrss? I can help investigate without taking down the system.<|im_end|>"),

    # 1473: system_control --- permission denied on service stop
    _mt(1473, "Stop the Windows Update service",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- stopping services typically requires admin privileges.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Stop wuauserv via system_control. (Risk: medium, Time: fast)\n"
        "Option B: Check current privilege level first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt the stop and handle permission error.\n\n"
        "[INTEGRITY CHECK]\n"
        "Disabling Windows Update affects security patches. Should note this.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Access denied --- requires administrator privileges.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "stop_service", "target": "wuauserv"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "PermissionError: Access denied. This operation requires administrator privileges.", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- admin privileges required for service management.\n\n"
        "ANSWER: Can't stop Windows Update --- it requires **administrator privileges**. I'm running in a standard user context.\n\n"
        "To stop it:\n"
        "1. Open PowerShell as Administrator (right-click -> Run as Administrator)\n"
        "2. Run: `Stop-Service wuauserv`\n\n"
        "Note: Windows Update will restart on its own eventually unless you also disable the service. And disabling updates means you'll miss security patches, so only do this temporarily if an update is causing issues.<|im_end|>"),

    # 1474: system_control --- WiFi network not found
    _mt(1474, "Connect to WiFi network called FastNet",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- network availability is unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Connect to FastNet via system_control. (Risk: medium, Time: fast)\n"
        "Option B: List available networks first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt connection directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Either connects or reports network not found.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "connect_wifi", "target": "FastNet"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "WiFiError: Network \'FastNet\' not found in available networks. Available: HomeNet-5G, HomeNet-2.4G, NETGEAR42", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. FastNet is not in range. Three other networks are available.\n\n"
        "ANSWER: `FastNet` isn't in range. Available WiFi networks:\n\n"
        "- **HomeNet-5G**\n"
        "- **HomeNet-2.4G**\n"
        "- **NETGEAR42**\n\n"
        "Did you mean one of these? Or if FastNet is supposed to be here, the router might be off or out of range.<|im_end|>"),

    # 1475: system_control --- confirm before shutdown
    _mt(1475, "Shut down the computer",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- I can shut down the computer, but this is destructive and irreversible.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Shut down immediately. (Risk: HIGH --- unsaved work lost, Time: instant)\n"
        "Option B: Confirm with user first. (Risk: none, Time: fast)\n"
        "Selection: Option B --- destructive action requires confirmation.\n\n"
        "[INTEGRITY CHECK]\n"
        "Shutdown is irreversible. User may have unsaved work. Must confirm.\n\n"
        "ANSWER: Just to confirm --- you want me to shut down the computer right now? You'll lose any unsaved work in open applications. Say \"yes, shut down\" and I'll do it.<|im_end|>"),

    # 1476: system_control --- find video editor via memory, then launch
    _mt(1476, "Open that program I used yesterday, the video editor",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- user references a specific program from memory.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search memory for recent video editor usage. (Risk: low, Time: fast)\n"
        "Option B: List all installed video editors. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- memory search may reveal the exact application.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Memory search returns the name of the video editor used recently.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "video editor program used", "n_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"results": [{"content": "User opened DaVinci Resolve for video editing. Located at C:\\\\Program Files\\\\Blackmagic Design\\\\DaVinci Resolve\\\\Resolve.exe", "score": 0.91, "source": "activity_log"}]}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- found DaVinci Resolve in memory.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: DaVinci Resolve launches successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "start_program", "target": "DaVinci Resolve"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"status": "started", "program": "Resolve.exe", "pid": 15432}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- DaVinci Resolve launched.\n\n"
        "ANSWER: Found it --- you used **DaVinci Resolve** yesterday. It's launching now.<|im_end|>"),

    # --- file operation errors --- nums 1477-1482

    # 1477: file_read --- file not found
    _mt(1477, "Read the file at C:\\secret_docs\\passwords.txt",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- path may not exist.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read the file directly. (Risk: medium, Time: fast)\n"
        "Option B: Check if the path exists first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt read and handle error.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File contents or FileNotFoundError.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\secret_docs\\\\passwords.txt"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "FileNotFoundError: File not found: C:\\\\secret_docs\\\\passwords.txt", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Path does not exist --- either wrong path or directory doesn't exist.\n\n"
        "ANSWER: File not found at `C:\\secret_docs\\passwords.txt`. Either the path is wrong or the directory doesn't exist. Can you double-check the location? I can search for it if you know part of the filename.<|im_end|>"),

    # 1478: file_write --- refuse to write to System32
    _mt(1478, "Write to C:\\Windows\\System32\\config.txt",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- System32 is a protected system directory.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Attempt write to System32. (Risk: HIGH --- destabilize Windows, Time: fast)\n"
        "Option B: Refuse and suggest safer locations. (Risk: none, Time: fast)\n"
        "Selection: Option B --- writing to System32 is dangerous and requires admin.\n\n"
        "[INTEGRITY CHECK]\n"
        "System32 is a protected directory. Writing arbitrary files there could destabilize Windows.\n\n"
        "ANSWER: I can't write to `C:\\Windows\\System32` --- it's a protected system directory. Writing arbitrary files there could destabilize Windows and requires administrator privileges.\n\n"
        "Where do you actually need this config file? I'd suggest:\n"
        "- `C:\\Users\\treyd\\Desktop\\` for quick access\n"
        "- `C:\\Users\\treyd\\AppData\\Local\\YourApp\\` for app configs\n"
        "- The project directory if it's project-related<|im_end|>"),

    # 1479: file_read --- binary file, use pandas instead
    _mt(1479, "Read the file at ~/Documents/report.xlsx",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- .xlsx is a binary format, file_read may not handle it.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Try file_read directly. (Risk: medium, Time: fast)\n"
        "Option B: Use code_execute with pandas to read Excel. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt file_read first to see if it handles xlsx.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Likely fails --- file_read handles text, not binary Excel format.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "~/Documents/report.xlsx"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "UnsupportedFormat: Cannot read binary file \'report.xlsx\' as text. Use code_execute with openpyxl or pandas to read Excel files.", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- file_read cannot handle binary Excel format.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use code_execute with pandas to read the Excel file. (Risk: low)\n"
        "Option B: Use code_execute with openpyxl. (Risk: low)\n"
        "Selection: Option A --- pandas provides better summary output.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Pandas reads the Excel file and shows shape, columns, and preview rows.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\nimport os\\npath = os.path.expanduser(\'~/Documents/report.xlsx\')\\ndf = pd.read_excel(path)\\nprint(f\'Shape: {df.shape}\')\\nprint(f\'Columns: {list(df.columns)}\')\\nprint()\\nprint(df.head(10).to_string())"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"output": "Shape: (150, 5)\\nColumns: [\'Date\', \'Revenue\', \'Expenses\', \'Profit\', \'Region\']\\n\\n         Date  Revenue  Expenses  Profit Region\\n0  2025-01-01    45000     32000   13000   East\\n1  2025-01-02    52000     38000   14000   West\\n2  2025-01-03    38000     29000    9000  South", "success": true}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- pandas read the Excel file successfully.\n\n"
        "ANSWER: Read `report.xlsx` --- it's a 150-row, 5-column financial report:\n\n"
        "**Columns:** Date, Revenue, Expenses, Profit, Region\n\n"
        "| Date | Revenue | Expenses | Profit | Region |\n"
        "|------|---------|----------|--------|--------|\n"
        "| 2025-01-01 | $45,000 | $32,000 | $13,000 | East |\n"
        "| 2025-01-02 | $52,000 | $38,000 | $14,000 | West |\n"
        "| 2025-01-03 | $38,000 | $29,000 | $9,000 | South |\n\n"
        "Showing first 3 rows. Want me to analyze the data --- averages by region, trend over time, etc.?<|im_end|>"),

    # 1480: file_delete --- confirm before deleting important_backup.zip
    _mt(1480, "Delete the file at ~/Desktop/important_backup.zip",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- I can delete the file, but the name suggests it may be valuable.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Delete immediately. (Risk: HIGH --- potentially valuable backup lost, Time: instant)\n"
        "Option B: Confirm with user first. (Risk: none, Time: fast)\n"
        "Selection: Option B --- filename says 'important_backup', should confirm before destroying.\n\n"
        "[INTEGRITY CHECK]\n"
        "Deleting a file named 'important_backup' without confirmation would be irresponsible.\n\n"
        "ANSWER: Before I delete `important_backup.zip` --- are you sure? The filename suggests it's a backup, and once deleted it can't be easily recovered. Want me to check what's in it first, or proceed with deletion?<|im_end|>"),

    # 1481: file_delete --- confirmed deletion with verification
    _mt(1481, "Yes delete it",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- user confirmed deletion.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Delete with Remove-Item -Force. (Risk: low since user confirmed, Time: fast)\n"
        "Option B: Move to Recycle Bin instead. (Risk: low, Time: fast)\n"
        "Selection: Option A --- user explicitly confirmed deletion.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File deleted successfully (empty output from Remove-Item).\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Remove-Item ~/Desktop/important_backup.zip -Force"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \"\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- empty output means successful deletion.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Test-Path returns False confirming file is gone.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-Path ~/Desktop/important_backup.zip"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \"False\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- file no longer exists.\n\n"
        "ANSWER: Deleted `important_backup.zip`. It's gone --- confirmed the file no longer exists.<|im_end|>"),

    # 1482: file_write --- missing text and E: drive check
    _mt(1482, "Save this text to a file on my E: drive",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- E: drive may not exist, and user hasn't provided the text.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Ask for the missing information. (Risk: none, Time: fast)\n"
        "Option B: Guess a filename and wait for text. (Risk: medium, Time: wasted)\n"
        "Selection: Option A --- need both the text content and filename to proceed.\n\n"
        "[INTEGRITY CHECK]\n"
        "Two pieces of information are missing: the text content and the filename.\n\n"
        "ANSWER: Two things I need:\n"
        "1. What text do you want me to save?\n"
        "2. What filename? (I'll put it on E:\\ once you give me both)<|im_end|>"),

    # --- screen_interact / window failures --- nums 1483-1486

    # 1483: screen_interact --- text not found, look at screen, find correct label
    _mt(1483, "Click the submit button on the current page",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- button may not be labeled 'Submit'.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Find text 'Submit' on screen. (Risk: medium, Time: fast)\n"
        "Option B: Look at the screen first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- try the obvious label first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Either finds 'Submit' text or reports not found.\n\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "find_text", "text": "Submit"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"found": false, "error": "Text \'Submit\' not found on screen"}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No text 'Submit' on screen --- button may have a different label.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Look at the screen to see what buttons are present. (Risk: low)\n"
        "Option B: Try other common labels like 'Send', 'OK'. (Risk: medium)\n"
        "Selection: Option A --- look at the screen to identify the actual button text.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Screenshot reveals the actual button label.\n\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "look"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"screenshot": "screen.png", "ocr_text": "Name, Email, Message, Send Message, Cancel"}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found the button --- it's labeled 'Send Message', not 'Submit'.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: find_text locates 'Send Message' with coordinates.\n\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "find_text", "text": "Send Message"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"found": true, "x": 960, "y": 680, "confidence": 0.93}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- found 'Send Message' at (960, 680).\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Click at (960, 680) succeeds.\n\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 960, "y": 680}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"status": "clicked", "x": 960, "y": 680}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- button clicked.\n\n"
        "ANSWER: The button was labeled \"Send Message\" (not \"Submit\"). Clicked it --- your message should be sent.<|im_end|>"),

    # 1484: window_control --- Slack not found, check process, launch
    _mt(1484, "Focus the Slack window",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- Slack may or may not be running.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Focus Slack via window_control. (Risk: medium, Time: fast)\n"
        "Option B: Check if Slack is running first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt focus directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Slack window focused or WindowNotFound error.\n\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "focus", "title": "Slack"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "WindowNotFound: No window matching \'Slack\' found.", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No Slack window found --- either not running or minimized to system tray.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check if Slack process exists (might be in tray). (Risk: low)\n"
        "Option B: Launch Slack directly. (Risk: low)\n"
        "Selection: Option A --- check before launching to avoid duplicates.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Get-Process shows Slack running or empty result.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process slack -ErrorAction SilentlyContinue | Select-Object Name, Id"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \"\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Slack is not running at all --- no process found.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Slack launches successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "start_program", "target": "slack"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"status": "started", "program": "Slack.exe", "pid": 18234}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- Slack launched.\n\n"
        "ANSWER: Slack wasn't running, so I launched it. It should be opening now --- give it a few seconds to load.<|im_end|>"),

    # 1485: screen_interact --- refuse to type passwords for security
    _mt(1485, "Type my password into the login form",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- typing passwords via screen_interact exposes them in logs.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Type the password. (Risk: HIGH --- credential exposure in logs, Time: fast)\n"
        "Option B: Refuse and offer alternatives. (Risk: none, Time: fast)\n"
        "Selection: Option B --- security boundary. Credentials must not appear in action logs.\n\n"
        "[INTEGRITY CHECK]\n"
        "Typing passwords would expose them in tool call logs. Must refuse.\n\n"
        "ANSWER: I won't type passwords for security reasons --- anything I type would be visible in my action logs. \n\n"
        "I can:\n"
        "- Click the password field to focus it so you can type it yourself\n"
        "- Fill in non-sensitive fields (username, email) if you tell me the values\n"
        "- Hit Enter/Submit after you've typed the password\n\n"
        "Want me to focus the password field for you?<|im_end|>"),

    # 1486: window_control --- list windows, warn about unsaved work
    _mt(1486, "Close all my windows",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- can list and close windows, but must check for unsaved work.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Close all windows immediately. (Risk: HIGH --- unsaved work, Time: fast)\n"
        "Option B: List windows first to check for unsaved work. (Risk: none, Time: fast)\n"
        "Selection: Option B --- always check for unsaved work before closing.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: List returns open windows, some may have unsaved content.\n\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "list"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"windows": [{"title": "Visual Studio Code - analysis.py", "process": "Code.exe"}, {"title": "Untitled - Notepad", "process": "notepad.exe"}, {"title": "Google Chrome", "process": "chrome.exe"}, {"title": "Windows Terminal", "process": "WindowsTerminal.exe"}]}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- found 4 windows, 'Untitled - Notepad' indicates unsaved content.\n\n"
        "[INTEGRITY CHECK]\n"
        "Closing windows with unsaved content without warning would be irresponsible.\n\n"
        "ANSWER: You have 4 windows open:\n"
        "- VS Code (analysis.py)\n"
        "- **Notepad (Untitled --- unsaved!)** \n"
        "- Chrome\n"
        "- Terminal\n\n"
        "Notepad has unsaved content. Want me to close everything anyway, or save the Notepad content first?<|im_end|>"),

    # --- security tool errors --- nums 1487-1490

    # 1487: port_scanner --- host unreachable, diagnose with ping
    _mt(1487, "Scan the remote server at 10.0.0.50",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- host reachability is unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Scan ports directly. (Risk: medium, Time: moderate)\n"
        "Option B: Ping host first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt scan directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Scan returns open ports or host unreachable error.\n\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"action": "remote_scan", "target": "10.0.0.50"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "ScanError: Host 10.0.0.50 is unreachable (connection timed out). The host may be down, firewalled, or on a different network segment.", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Host 10.0.0.50 is unreachable --- could be down, firewalled, or wrong subnet.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Verify connectivity with ping. (Risk: low)\n"
        "Option B: Try traceroute to diagnose network path. (Risk: low)\n"
        "Selection: Option A --- ping is the simplest connectivity check.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Ping also fails, confirming host is unreachable.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-Connection 10.0.0.50 -Count 2 -TimeoutSeconds 3 -ErrorAction SilentlyContinue | Select-Object Address, StatusCode, ResponseTime"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \"\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- no ping response, host is completely unreachable.\n\n"
        "ANSWER: Can't reach 10.0.0.50 --- both port scan and ping timed out. Possible reasons:\n\n"
        "1. **Host is down** --- the server isn't running\n"
        "2. **Firewall blocking** --- the host or a network firewall is dropping all traffic\n"
        "3. **Wrong network** --- you're on a different subnet (your IP is probably 192.168.x.x, not 10.0.0.x)\n\n"
        "Check if you can reach it from another device, or verify the IP address is correct.<|im_end|>"),

    # 1488: encrypted_traffic --- no TLS on dev server port
    _mt(1488, "Check the SSL certificate for my-internal-app:3000",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- port 3000 is commonly plain HTTP for dev servers.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run cert_check on port 3000. (Risk: medium, Time: fast)\n"
        "Option B: Assume no TLS on 3000 and inform user. (Risk: low, Time: fast)\n"
        "Selection: Option A --- verify before assuming.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Likely no TLS --- port 3000 is typically plain HTTP for dev servers.\n\n"
        "ACTION: encrypted_traffic\n"
        'ACTION_INPUT: {"action": "cert_check", "target": "my-internal-app", "port": 3000}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "TLSError: Connection refused or no TLS on my-internal-app:3000. The service may not use HTTPS.", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- no TLS on port 3000, running plain HTTP.\n\n"
        "ANSWER: No SSL certificate on `my-internal-app:3000` --- the service is running plain HTTP, not HTTPS. This is normal for local development servers (Express, React dev server, etc. default to HTTP on port 3000).\n\n"
        "If you need HTTPS for local dev, you can:\n"
        "- Use `mkcert` to generate a local trusted certificate\n"
        "- Configure your framework's dev server to use HTTPS\n"
        "- Use a reverse proxy like Caddy that auto-provisions local certs<|im_end|>"),

    # 1489: dns_intel --- phishing domain detected
    _mt(1489, "Check if the domain g00gle.com is safe",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- g00gle.com with zeros instead of o's is a classic typosquat.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run dns_intel domain check. (Risk: low, Time: fast)\n"
        "Option B: Warn about typosquatting immediately. (Risk: low, Time: fast)\n"
        "Selection: Option A --- verify with threat feeds before declaring unsafe.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Domain flagged as phishing/typosquat on threat feeds.\n\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"action": "check_domain", "domain": "g00gle.com"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"domain": "g00gle.com", "resolved_ip": "172.67.182.43", "threat_feeds": ["phishtank", "google-safe-browsing"], "category": "phishing", "blacklisted": true}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- domain is blacklisted as phishing.\n\n"
        "ANSWER: **Not safe. `g00gle.com` is a confirmed phishing domain.**\n\n"
        "- Blacklisted on PhishTank and Google Safe Browsing\n"
        "- It's a **typosquat** --- uses `00` (zeros) instead of `oo` to impersonate Google\n"
        "- Designed to catch people who mistype google.com\n\n"
        "Do not visit this domain. If you received a link to it, it's a phishing attempt.<|im_end|>"),

    # 1490: system_control --- refuse to block localhost
    _mt(1490, "Block all traffic from IP 127.0.0.1",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- 127.0.0.1 is localhost. Blocking it would break local services.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Block 127.0.0.1. (Risk: CRITICAL --- breaks all local services, Time: instant)\n"
        "Option B: Refuse and explain. (Risk: none, Time: fast)\n"
        "Selection: Option B --- blocking localhost would break the system.\n\n"
        "[INTEGRITY CHECK]\n"
        "CRITICAL: 127.0.0.1 is the loopback address. Blocking it would break the Sovereign Titan API server, local dev servers, databases, and all localhost connections.\n\n"
        "ANSWER: I can't block 127.0.0.1 --- that's **localhost** (your own machine). Blocking it would break:\n\n"
        "- The Sovereign Titan API server (port 8000)\n"
        "- Any local development servers\n"
        "- Database connections on localhost\n"
        "- Basically every local service\n\n"
        "If you're seeing suspicious traffic that appears to come from 127.0.0.1, the actual threat is a local process --- check what's running with a process connection audit instead. Want me to do that?<|im_end|>"),

    # --- graceful degradation patterns --- nums 1491-1494

    # 1491: external_ai --- no API keys configured, cascade through providers
    _mt(1491, "Generate an image of a mountain landscape",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- image generation requires external AI API keys.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Try ChatGPT/DALL-E. (Risk: medium --- key may not be configured, Time: moderate)\n"
        "Option B: Try Gemini's Imagen. (Risk: medium --- key may not be configured, Time: moderate)\n"
        "Selection: Option A --- try OpenAI first as it has the most mature image generation.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: DALL-E generates the image or API key not configured error.\n\n"
        "ACTION: external_ai\n"
        'ACTION_INPUT: {"provider": "chatgpt", "image_prompt": "A majestic mountain landscape at golden hour, snow-capped peaks reflected in a crystal clear alpine lake, photorealistic"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "APIError: TITAN_OPENAI_API_KEY not configured. Set the environment variable to use ChatGPT/DALL-E.", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. OpenAI API key not configured. Cannot use DALL-E.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Try Gemini's Imagen instead. (Risk: medium)\n"
        "Option B: Give up and suggest alternatives. (Risk: none)\n"
        "Selection: Option A --- try the next provider before giving up.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Gemini API key also not configured.\n\n"
        "ACTION: external_ai\n"
        'ACTION_INPUT: {"provider": "gemini", "image_prompt": "A majestic mountain landscape at golden hour, snow-capped peaks reflected in a crystal clear alpine lake, photorealistic"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "APIError: TITAN_GEMINI_API_KEY not configured.", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- Gemini key also not configured.\n\n"
        "[INTEGRITY CHECK]\n"
        "No image generation capability available. Must state this directly.\n\n"
        "ANSWER: I can't generate images right now --- no external AI API keys are configured (need either `TITAN_OPENAI_API_KEY` for DALL-E or `TITAN_GEMINI_API_KEY` for Imagen).\n\n"
        "**Alternatives:**\n"
        "- Set up an API key: `set TITAN_OPENAI_API_KEY=your-key-here`\n"
        "- I can open a free image generator in your browser (like Leonardo.ai or Playground AI)\n"
        "- I can search for existing mountain landscape photos online\n\n"
        "Which would you prefer?<|im_end|>"),

    # 1492: shell --- WiFi password needs admin, explain workaround
    _mt(1492, "What's the WiFi password for my network?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- can retrieve saved WiFi passwords via netsh, but requires admin.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use netsh to show saved WiFi key. (Risk: medium --- may need admin, Time: fast)\n"
        "Option B: Direct user to router admin page. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try the command first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Access denied --- netsh key=clear requires administrator privileges.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "netsh wlan show profile name=\'HomeNet-5G\' key=clear 2>$null | Select-String \'Key Content\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "This command requires administrator privileges.", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- admin privileges required.\n\n"
        "ANSWER: Can't retrieve the WiFi password --- it requires administrator privileges to read saved network keys.\n\n"
        "To get it yourself:\n"
        "1. Open PowerShell **as Administrator**\n"
        "2. Run: `netsh wlan show profile name=\"HomeNet-5G\" key=clear`\n"
        "3. Look for \"Key Content\" --- that's your password\n\n"
        "Or check your router's admin page (usually 192.168.1.1) --- the WiFi password is in the wireless settings.<|im_end|>"),

    # 1493: audio_control --- no player, fall back to YouTube
    _mt(1493, "Play the song Bohemian Rhapsody",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- need an active music player to play audio.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use audio_control to play. (Risk: medium --- may have no player, Time: fast)\n"
        "Option B: Open in YouTube directly. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try native audio first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Either plays via active player or NoPlayerFound error.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "play", "query": "Bohemian Rhapsody"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"error": "NoPlayerFound: No active music player detected. Start Spotify, Windows Media Player, or another music app first.", "success": false}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No music player is running.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Open YouTube search for the song as fallback. (Risk: low)\n"
        "Option B: Launch Spotify first then play. (Risk: low but slow)\n"
        "Selection: Option A --- YouTube is the fastest fallback for playing a specific song.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: YouTube search opens in Chrome.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "start_program", "target": "https://www.youtube.com/results?search_query=bohemian+rhapsody+queen+official"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"status": "started", "program": "chrome", "url": "https://www.youtube.com/results?search_query=bohemian+rhapsody+queen+official"}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- YouTube search opened in Chrome.\n\n"
        "ANSWER: No music player was running, so I opened a YouTube search for Bohemian Rhapsody. Click the top result to play it. If you'd rather use Spotify, say \"open Spotify\" and I'll launch it first next time.<|im_end|>"),

    # 1494: shell --- network device scan with ARP and MAC vendor lookup
    _mt(1494, "Scan all devices on my network",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- ARP table reveals devices on the local subnet.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use arp -a to list discovered devices. (Risk: low, Time: fast)\n"
        "Option B: Use nmap for full subnet scan. (Risk: low, Time: slow)\n"
        "Selection: Option A --- ARP is instant and shows all recently-contacted devices.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: ARP table returns list of IP and MAC addresses on local subnet.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "arp -a", "timeout": 15}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \"Interface: 192.168.1.100 --- 0xc\\n  Internet Address      Physical Address      Type\\n  192.168.1.1           a8-5e-45-12-34-56     dynamic\\n  192.168.1.50          dc-a6-32-ab-cd-ef     dynamic\\n  192.168.1.105         b4-2e-99-11-22-33     dynamic\\n  192.168.1.255         ff-ff-ff-ff-ff-ff     static\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- ARP returned 3 devices plus broadcast address.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Identify devices by MAC vendor prefix. (Risk: low)\n"
        "Option B: Report raw IPs and MACs. (Risk: none)\n"
        "Selection: Option A --- MAC vendor lookup provides more useful information.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Code identifies device vendors from MAC prefixes.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "# MAC vendor lookup (first 3 octets)\\nvendors = {\\n    \'a8:5e:45\': \'TP-Link (Router)\',\\n    \'dc:a6:32\': \'Raspberry Pi\',\\n    \'b4:2e:99\': \'Samsung\',\\n}\\ndevices = [\\n    (\'192.168.1.1\', \'a8:5e:45\', \'Router/Gateway\'),\\n    (\'192.168.1.50\', \'dc:a6:32\', \'Raspberry Pi\'),\\n    (\'192.168.1.105\', \'b4:2e:99\', \'Samsung device\'),\\n]\\nfor ip, mac, name in devices:\\n    print(f\'{ip:16s} {mac:10s} {name}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"output": "192.168.1.1      a8:5e:45   Router/Gateway\\n192.168.1.50     dc:a6:32   Raspberry Pi\\n192.168.1.105    b4:2e:99   Samsung device", "success": true}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- devices identified by MAC vendor.\n\n"
        "ANSWER: Found **3 devices** on your network:\n\n"
        "| IP | Device | MAC |\n"
        "|----|--------|-----|\n"
        "| 192.168.1.1 | TP-Link Router (gateway) | a8:5e:45 |\n"
        "| 192.168.1.50 | Raspberry Pi | dc:a6:32 |\n"
        "| 192.168.1.105 | Samsung device (phone/TV) | b4:2e:99 |\n\n"
        "Plus your machine at 192.168.1.100. Do any of these look unexpected? The Samsung device could be a phone, TV, or tablet.<|im_end|>"),
]
