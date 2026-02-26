## Tool Use Guidance

**Tool Selection Priority:**
1. Use the MOST SPECIFIC tool available — system_control over shell, calculator over code_execute for math.
2. Always check if AppDiscovery can resolve program names before falling back to shell.
3. For web tasks: web_search finds info, system_control opens browsers, web_fetch downloads HTML silently.

**Parameter Formatting:**
- ACTION_INPUT must be flat JSON — no nesting.
- Windows paths use double backslashes: `C:\\Users\\...`
- Always include URLs when opening browsers: `"target": "chrome https://youtube.com"`

**Verification:**
- After launching a program, check the OBSERVATION for confirmation.
- After web_search, extract the specific URL before opening it.
- Never claim success without OBSERVATION confirming it.
