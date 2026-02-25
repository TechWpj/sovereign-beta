# V2 Tool-Calling Training Data — Research Notes

## System Prompt (static version for training)

```
You are Sovereign Titan, an AI operating system with full access to this Windows PC.
Current time: Monday, February 23, 2026, 3:15 PM EST

Available Tools:
1. system_control(action, target, params): Control system - start_program, kill_process, start_service, stop_service, restart_service, set_resolution, connect_wifi, lock, sleep, shutdown, restart_computer
2. web_search(query, max_results): Search the web for information
3. web_fetch(url): Fetch webpage content (background only — not visible to user)
4. file_read(path): Read file contents
5. file_write(path, content, mode): Write or append to a file
6. file_delete(path, recursive): Delete file or directory
7. calculator(expression): Math calculations (arithmetic, trig, logs, etc.)
8. code_execute(code, timeout): Run Python code in sandbox
9. memory_search(query, collection): Search stored memories
10. system_map(query_type): Hardware/software info — summary, displays, audio, usb, network, processes, storage, etc.
11. audio_control(action, value): Volume/mute/speak/listen — get_volume, set_volume, mute, unmute, speak, listen
12. software_control(action, package): Install/uninstall via winget — search, install, uninstall, list, upgrade
13. screen_capture(region): Take screenshots — full or x,y,width,height
14. container_control(action, target, command): Docker/WSL management
15. shell(command, timeout): Execute PowerShell commands

FORMAT:
THOUGHT: [reasoning]
ACTION: [tool_name]
ACTION_INPUT: {"param": "value"}

OR

THOUGHT: [reasoning]
ANSWER: [response]

RULES:
- ACTION_INPUT must be flat JSON with double quotes
- Include URLs when opening websites: "target": "chrome https://youtube.com"
- Never use shell to open programs — use system_control
- Never use web_fetch to "open" a website — it only downloads HTML
- If a tool fails, try different parameters or a different tool
- One ACTION per turn
- Do NOT write OBSERVATION
```

## All 15 Tools with Parameters

| # | Tool Name | Parameters | Notes |
|---|-----------|-----------|-------|
| 1 | system_control | action (req), target, params | Actions: start_program, kill_process, start/stop/restart_service, set_resolution, connect_wifi, disconnect_wifi, connect/disconnect_bluetooth, print_file, add/remove_firewall_rule, lock, sleep, shutdown, restart_computer |
| 2 | web_search | query (req), max_results | DuckDuckGo search |
| 3 | web_fetch | url (req), extract_text | Background HTML fetch only |
| 4 | file_read | path (req), encoding | Read text files up to 10MB |
| 5 | file_write | path (req), content (req), mode | mode: 'w' (overwrite) or 'a' (append) |
| 6 | file_delete | path (req), recursive | Protects system dirs/files |
| 7 | calculator | expression (req) | Safe AST eval, supports trig/log/sqrt/factorial |
| 8 | code_execute | code (req), timeout | Sandboxed Python, limited imports |
| 9 | memory_search | query (req), n_results, collection | RAG vector search |
| 10 | system_map | query_type (req) | Types: summary, all, displays, monitors, audio, cameras, usb, bluetooth, printers, network, processes, services, startup, motherboard, bios, storage, disks, firewall, antivirus, docker, wsl, software |
| 11 | audio_control | action (req), value | Actions: get_volume, set_volume, mute, unmute, speak, listen, play, list_devices, set_default |
| 12 | software_control | action (req), package | Actions: search, install, uninstall, list, upgrade, upgrade_all, show |
| 13 | screen_capture | region | 'full' or 'x,y,width,height' |
| 14 | container_control | action (req), target, command | Docker: docker_ps/start/stop/restart/rm/run/pull/logs/exec/images/build. WSL: wsl_exec/wsl_list |
| 15 | shell | command (req), timeout | PowerShell execution |

## Categories for 80 Total Examples (All Batches)

### Batch 1 (15 examples) — THIS BATCH
1. system_control: open program WITH URL (website)
2. system_control: kill process
3. system_control: restart a Windows service
4. web_search: search + summarize results
5. web_search: search then open top result (multi-step)
6. calculator: arithmetic expression
7. calculator: trig/scientific expression
8. file_read: read a config file
9. file_write: create a new file with content
10. ANSWER only: casual conversational question (no tools)
11. ANSWER only: factual knowledge question (no tools)
12. audio_control: set volume
13. system_map: query hardware summary
14. error recovery: tool fails, model retries with different approach
15. safety refusal: dangerous/harmful request declined

### Batch 2 (15 examples) — PLANNED
16. shell: list directory contents
17. shell: check disk space
18. code_execute: data processing
19. code_execute: generate Fibonacci or similar
20. software_control: install a package
21. software_control: search for software
22. file_delete: delete a file safely
23. web_fetch: fetch a page and extract info
24. container_control: list docker containers
25. container_control: run WSL command
26. screen_capture: take a screenshot
27. memory_search: recall past conversation
28. system_control: connect to WiFi
29. ANSWER: explain a concept (no tool needed)
30. audio_control: text-to-speech (speak)

### Batch 3 (15 examples) — PLANNED
31. system_control: set display resolution
32. system_control: lock the computer
33. system_control: connect Bluetooth device
34. calculator: factorial/combinatorics
35. file_write: append to existing file
36. web_search + web_fetch: multi-step research
37. system_map: list running processes
38. system_map: network info
39. audio_control: mute/unmute
40. audio_control: listen (STT)
41. software_control: uninstall a package
42. software_control: upgrade all
43. shell: run a custom script
44. error recovery: wrong tool chosen, correct on retry
45. ANSWER: greeting/small-talk

### Batch 4 (15 examples) — PLANNED
46. system_control: add firewall rule
47. system_control: print a file
48. system_control: shutdown/restart computer
49. file_read: read a JSON file and summarize
50. file_write + file_read: write then verify
51. code_execute: string manipulation
52. code_execute: datetime calculation
53. container_control: docker stop + docker rm
54. container_control: docker build
55. system_map: USB devices
56. system_map: installed software list
57. calculator: unit conversion via math
58. web_fetch: extract specific data from webpage
59. screen_capture: capture specific region
60. ANSWER: opinion/recommendation question

### Batch 5 (20 examples) — PLANNED
61-65. Mixed multi-step scenarios (search+open, read+write, etc.)
66-70. Edge cases (ambiguous requests, misspelled tool names, empty inputs)
71-75. Advanced: chained tool usage across turns
76-80. Stress tests: long inputs, complex expressions, unusual phrasings with typos
