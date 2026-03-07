"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 45).

Nums 3880-3899 (20 examples).
Focus: automation workflows, multi-step real-world tasks, power user patterns.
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

    # 3880: open dev tools layout
    _mt(3880, "Set up my dev workspace: VS Code, Chrome, and terminal",
        "<|im_start|>assistant\n"
        "THOUGHT: G:open dev workspace | H:none | N:launch 3 apps | T:system_control S:1/3\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Visual Studio Code\"}\n"
        "OBSERVATION: Launched Visual Studio Code (PID: 31000)\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: VS Code open | S:2/3\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Google Chrome\"}\n"
        "OBSERVATION: Launched Google Chrome (PID: 31100)\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: Chrome open | S:3/3\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Windows Terminal\"}\n"
        "OBSERVATION: Launched Windows Terminal (PID: 31200)\n"
        "ANSWER: Dev workspace ready:\n- VS Code\n- Chrome\n- Windows Terminal\n"
        "<|im_end|>"),

    # 3881: morning briefing
    _mt(3881, "Give me a quick morning briefing",
        "<|im_start|>assistant\n"
        "THOUGHT: G:morning briefing | H:none | N:time + weather + calendar | T:clock S:1/3\n"
        "ACTION: clock\n"
        "ACTION_INPUT: {}\n"
        "OBSERVATION: 2025-03-07 08:30:00 CST (Friday)\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: Friday 8:30 AM | S:2/3 check weather\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"weather today March 7 2025\"}\n"
        "OBSERVATION: Today: Partly cloudy, high 72°F, low 50°F, 10% rain\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: weather done | S:3/3 check system status\n"
        "ACTION: system_map\n"
        "ACTION_INPUT: {\"query_type\": \"summary\"}\n"
        "OBSERVATION: CPU: 5%, RAM: 45%, GPU: idle, Uptime: 12h, Disk: 67% free\n"
        "ANSWER: **Good morning! Friday, March 7, 2025 — 8:30 AM**\n\n**Weather:** Partly cloudy, 72°F high, 10% rain chance\n\n**System:** Healthy — CPU 5%, RAM 45%, GPU idle, 12h uptime\n\nHave a productive day!\n"
        "<|im_end|>"),

    # 3882: automate git workflow
    _mt(3882, "Create a branch, make a commit, and push it",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git branch + commit + push | H:changes ready | N:git workflow | T:shell S:1/3\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git checkout -b feature/anti-bleed-prompts\"}\n"
        "OBSERVATION: Switched to a new branch 'feature/anti-bleed-prompts'\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: branch created | S:2/3 stage and commit\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git add sovereign_titan/agents/prompts.py tests/test_app_discovery.py && git commit -m 'Add anti-bleed prompts for reasoning/coding + AppDiscovery tests'\"}\n"
        "OBSERVATION: [feature/anti-bleed-prompts def5678] Add anti-bleed prompts for reasoning/coding + AppDiscovery tests\n 2 files changed, 460 insertions(+)\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: committed | S:3/3 push to remote\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git push -u origin feature/anti-bleed-prompts\"}\n"
        "OBSERVATION: To https://github.com/TechWpj/sovereign.git\n * [new branch]      feature/anti-bleed-prompts -> feature/anti-bleed-prompts\nBranch 'feature/anti-bleed-prompts' set up to track 'origin/feature/anti-bleed-prompts'.\n"
        "ANSWER: Done!\n\n1. Created branch `feature/anti-bleed-prompts`\n2. Committed 2 files (+460 lines)\n3. Pushed to origin\n\nReady for a PR.\n"
        "<|im_end|>"),

    # 3883: project health check
    _mt(3883, "Run a full project health check",
        "<|im_start|>assistant\n"
        "THOUGHT: G:full project health check | H:none | N:lint + test + coverage | T:shell S:1/3\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"ruff check sovereign_titan/ --statistics 2>&1 | tail -3\"}\n"
        "OBSERVATION: 2 E501 Line too long\n1 F401 Unused import\n3 errors found\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: 3 lint issues | S:2/3 run tests\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pytest tests/ -x -q 2>&1 | tail -3\"}\n"
        "OBSERVATION: 847 passed, 1 skipped in 42.8s\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: all tests pass | S:3/3 check type safety\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"mypy sovereign_titan/ --ignore-missing-imports 2>&1 | tail -1\"}\n"
        "OBSERVATION: Found 2 errors in 2 files (checked 45 source files)\n"
        "ANSWER: **Project Health Check:**\n\n| Check | Result | Status |\n|-------|--------|--------|\n| Linting (ruff) | 3 issues | Warning |\n| Tests (pytest) | 847 passed, 1 skip | Pass |\n| Types (mypy) | 2 errors in 2 files | Warning |\n\nOverall: **Healthy** — all tests pass. Minor lint and type issues to clean up.\n"
        "<|im_end|>"),

    # 3884: night mode setup
    _tc(3884, "Switch to dark mode and lower brightness",
        "THOUGHT: G:dark mode + lower brightness | H:none | N:system settings | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Set-ItemProperty -Path 'HKCU:\\\\SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Themes\\\\Personalize' -Name 'AppsUseLightTheme' -Value 0; Set-ItemProperty -Path 'HKCU:\\\\SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Themes\\\\Personalize' -Name 'SystemUsesLightTheme' -Value 0; echo 'Dark mode enabled'\"}\n"
        "OBSERVATION: Dark mode enabled\n"
        "ANSWER: Dark mode enabled for both apps and system. You may need to restart some apps to see the change."),

    # 3885: search codebase for pattern
    _tc(3885, "Find all places where we catch generic exceptions",
        "THOUGHT: G:find bare except clauses | H:project | N:code search | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"grep -rn 'except Exception\\|except:' sovereign_titan/ --include='*.py'\"}\n"
        "OBSERVATION: sovereign_titan/agents/react.py:785:        except Exception as e:\nsovereign_titan/agents/react.py:1205:        except Exception:\nsovereign_titan/tools/web_search.py:67:        except Exception as e:\nsovereign_titan/tools/shell_tool.py:45:            except:\nsovereign_titan/cognitive/model_nexus.py:198:        except Exception as e:\n"
        "ANSWER: Found **5 generic exception catches**:\n\n| File | Line | Pattern |\n|------|------|---------|\n| react.py | 785 | `except Exception as e` |\n| react.py | 1205 | `except Exception` (bare!) |\n| web_search.py | 67 | `except Exception as e` |\n| shell_tool.py | 45 | `except:` (bare!) |\n| model_nexus.py | 198 | `except Exception as e` |\n\nThe bare `except:` in shell_tool.py:45 and react.py:1205 should be made specific."),

    # 3886: generate a requirements hash
    _tc(3886, "Create a lock file hash for reproducible installs",
        "THOUGHT: G:hash requirements for reproducibility | H:requirements.txt | N:hash generation | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import hashlib\\nwith open('requirements.txt', 'rb') as f:\\n    content = f.read()\\nhash_val = hashlib.sha256(content).hexdigest()[:16]\\nf'requirements.txt hash: {hash_val}\\\\nPackages: {len(content.decode().strip().splitlines())}\\\\nSize: {len(content)} bytes'\"}\n"
        "OBSERVATION: requirements.txt hash: a7b3c2d4e5f6a8b9\\nPackages: 67\\nSize: 2840 bytes\n"
        "ANSWER: Requirements fingerprint: `a7b3c2d4e5f6a8b9` (67 packages, 2840 bytes). Use this hash to verify the file hasn't changed."),

    # 3887: open multiple URLs
    _mt(3887, "Open GitHub, Stack Overflow, and the Python docs",
        "<|im_start|>assistant\n"
        "THOUGHT: G:open 3 websites | H:none | N:browser navigate | T:shell S:1/1\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Start-Process 'https://github.com'; Start-Process 'https://stackoverflow.com'; Start-Process 'https://docs.python.org/3/'\"}\n"
        "OBSERVATION: \n"
        "ANSWER: Opened all three in your browser:\n1. GitHub\n2. Stack Overflow\n3. Python Docs\n"
        "<|im_end|>"),

    # 3888: clean Python cache files
    _tc(3888, "Clean up all __pycache__ directories",
        "THOUGHT: G:remove __pycache__ dirs | H:project | N:cleanup | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$dirs = Get-ChildItem -Path . -Directory -Recurse -Filter '__pycache__'; $count = $dirs.Count; $dirs | Remove-Item -Recurse -Force; \\\"Removed $count __pycache__ directories\\\"\"}\n"
        "OBSERVATION: Removed 24 __pycache__ directories\n"
        "ANSWER: Cleaned up **24 __pycache__ directories**."),

    # 3889: quick API test
    _tc(3889, "Send a test message to the Titan API",
        "THOUGHT: G:test Titan chat API | H:API on 8000 | N:HTTP POST | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import urllib.request, json, time\\ndata = json.dumps({'model': 'qwen2.5-14b-instruct', 'messages': [{'role': 'user', 'content': 'Say hello in one word'}], 'max_tokens': 10}).encode()\\nreq = urllib.request.Request('http://localhost:8000/v1/chat/completions', data=data)\\nreq.add_header('Content-Type', 'application/json')\\nstart = time.time()\\nresp = json.loads(urllib.request.urlopen(req).read())\\nelapsed = (time.time() - start) * 1000\\nreply = resp['choices'][0]['message']['content']\\nf'Response: {reply}\\\\nLatency: {elapsed:.0f}ms\\\\nTokens: {resp[\\\"usage\\\"][\\\"completion_tokens\\\"]}'\"}\n"
        "OBSERVATION: Response: Hello!\\nLatency: 342ms\\nTokens: 3\n"
        "ANSWER: Titan API test — working!\n\n| Metric | Value |\n|--------|-------|\n| Response | \"Hello!\" |\n| Latency | 342ms |\n| Tokens | 3 |"),

    # 3890: check git branches
    _tc(3890, "List all my git branches",
        "THOUGHT: G:list git branches | H:git repo | N:branch list | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git branch -a --sort=-committerdate | head -10\"}\n"
        "OBSERVATION: * master\n  feature/anti-bleed-prompts\n  feature/dag-executor\n  feature/uwp-apps\n  remotes/origin/main\n  remotes/origin/master\n  remotes/origin/feature/anti-bleed-prompts\n"
        "ANSWER: Git branches (most recent first):\n\n| Branch | Location |\n|--------|---------|\n| **master** (current) | Local |\n| feature/anti-bleed-prompts | Local + Remote |\n| feature/dag-executor | Local |\n| feature/uwp-apps | Local |\n| main | Remote only |"),

    # 3891: watch GPU temperature during inference
    _tc(3891, "Monitor GPU temperature during model inference",
        "THOUGHT: G:monitor GPU temp | H:none | N:real-time monitoring | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import subprocess, time\\ntemps = []\\nfor _ in range(5):\\n    out = subprocess.run(['powershell', '-Command', '(Get-CimInstance -Namespace root/WMI -ClassName MSAcpi_ThermalZoneTemperature -ErrorAction SilentlyContinue).CurrentTemperature'], capture_output=True, text=True)\\n    if out.stdout.strip():\\n        celsius = int(out.stdout.strip()) / 10 - 273.15\\n        temps.append(celsius)\\n    time.sleep(1)\\nif temps:\\n    f'GPU temp over 5s: min={min(temps):.0f}°C, max={max(temps):.0f}°C, avg={sum(temps)/len(temps):.0f}°C'\\nelse:\\n    'Could not read temperature sensor'\"}\n"
        "OBSERVATION: GPU temp over 5s: min=61°C, max=63°C, avg=62°C\n"
        "ANSWER: GPU temperature monitoring (5 samples over 5s):\n\n| Metric | Value |\n|--------|-------|\n| Min | 61°C |\n| Max | 63°C |\n| Average | 62°C |\n\nStable and well within safe range (warning at 90°C)."),

    # 3892: create a simple HTTP server
    _tc(3892, "Start a quick file server in the current directory",
        "THOUGHT: G:start HTTP file server | H:none | N:python http server | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Start-Process python -ArgumentList '-m http.server 9000' -WindowStyle Hidden; echo 'File server running at http://localhost:9000'\"}\n"
        "OBSERVATION: File server running at http://localhost:9000\n"
        "ANSWER: File server running at **http://localhost:9000** — browse your current directory from any browser. Stop with `taskkill /F /IM python.exe` (be careful if Titan is also running)."),

    # 3893: validate YAML syntax
    _tc(3893, "Check if my YAML config is valid",
        "THOUGHT: G:validate YAML syntax | H:YAML file | N:parse check | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import yaml\\ntry:\\n    with open('config.yaml') as f:\\n        data = yaml.safe_load(f)\\n    f'Valid YAML! Keys: {list(data.keys())} ({len(str(data))} chars)'\\nexcept yaml.YAMLError as e:\\n    f'Invalid YAML: {e}'\"}\n"
        "OBSERVATION: Valid YAML! Keys: ['server', 'model', 'logging'] (245 chars)\n"
        "ANSWER: YAML is **valid**. Top-level keys: `server`, `model`, `logging`."),

    # 3894: disk usage by folder
    _tc(3894, "Which folders in the project are using the most space?",
        "THOUGHT: G:folder sizes in project | H:project dir | N:disk usage | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem -Directory | ForEach-Object { $size = (Get-ChildItem $_.FullName -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum; [PSCustomObject]@{Folder=$_.Name; SizeMB=[math]::Round($size/1MB,1)} } | Sort-Object SizeMB -Descending | Select-Object -First 10 | Format-Table\"}\n"
        "OBSERVATION: Folder             SizeMB\n------             ------\nfinetuned_models   10680.0\nnode_modules         312.5\nfrontend             145.2\nsovereign_titan       42.8\ntests                  8.5\nlogs                   3.2\n"
        "ANSWER: Project folder sizes:\n\n| Folder | Size |\n|--------|------|\n| finetuned_models | 10.7 GB |\n| node_modules | 313 MB |\n| frontend | 145 MB |\n| sovereign_titan | 43 MB |\n| tests | 8.5 MB |\n| logs | 3.2 MB |\n\nThe model file dominates at 10.7 GB."),

    # 3895: check for hardcoded secrets
    _tc(3895, "Scan the codebase for hardcoded API keys or secrets",
        "THOUGHT: G:scan for hardcoded secrets | H:project | N:security scan | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"grep -rn 'api_key\\|API_KEY\\|secret\\|password\\|token' sovereign_titan/ --include='*.py' | grep -v 'test\\|#\\|example\\|placeholder\\|changeme\\|__pycache__' | head -10\"}\n"
        "OBSERVATION: sovereign_titan/tools/external_ai.py:34:        api_key = os.environ.get('ANTHROPIC_API_KEY')\nsovereign_titan/tools/external_ai.py:52:        api_key = os.environ.get('OPENAI_API_KEY')\nsovereign_titan/api/server.py:18:        token = request.headers.get('Authorization')\n"
        "ANSWER: **No hardcoded secrets found.** All sensitive values use environment variables:\n\n| File | Line | Pattern |\n|------|------|---------|\n| external_ai.py | 34 | `os.environ.get('ANTHROPIC_API_KEY')` |\n| external_ai.py | 52 | `os.environ.get('OPENAI_API_KEY')` |\n| server.py | 18 | `request.headers.get('Authorization')` |\n\nAll properly reading from env vars or headers — good security practice."),

    # 3896: create a git PR (simulation)
    _tc(3896, "Create a pull request for the current branch",
        "THOUGHT: G:create GitHub PR | H:branch pushed | N:gh CLI | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"gh pr create --title 'Add anti-bleed prompts for reasoning/coding modes' --body 'Adds YOUR ROLE blocks and WRONG/RIGHT examples to REASONING_PROMPT and CODING_PROMPT to prevent role-bleed. Also adds 46 AppDiscovery unit tests.\\n\\nChanges:\\n- prompts.py: anti-bleed guards\\n- tests/test_app_discovery.py: new test suite\\n- ARCHITECTURE.md: changelog' --base main\"}\n"
        "OBSERVATION: https://github.com/TechWpj/sovereign/pull/42\n"
        "ANSWER: PR created: **[#42 Add anti-bleed prompts for reasoning/coding modes](https://github.com/TechWpj/sovereign/pull/42)**"),

    # 3897: convert timestamps
    _tc(3897, "Convert Unix timestamp 1709838600 to human readable",
        "THOUGHT: G:Unix timestamp conversion | H:timestamp | N:date conversion | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from datetime import datetime, timezone\\nts = 1709838600\\nutc = datetime.fromtimestamp(ts, tz=timezone.utc)\\nlocal = datetime.fromtimestamp(ts)\\nf'UTC:   {utc:%Y-%m-%d %H:%M:%S %Z}\\\\nLocal: {local:%Y-%m-%d %H:%M:%S CST}\\\\nDay:   {utc:%A}'\"}\n"
        "OBSERVATION: UTC:   2024-03-07 20:30:00 UTC\\nLocal: 2024-03-07 14:30:00 CST\\nDay:   Thursday\n"
        "ANSWER: Timestamp `1709838600`:\n\n| Zone | Date/Time |\n|------|----------|\n| UTC | 2024-03-07 20:30:00 |\n| CST | 2024-03-07 14:30:00 |\n| Day | Thursday |"),

    # 3898: check DNS resolution
    _tc(3898, "Resolve the IP address for api.github.com",
        "THOUGHT: G:DNS resolve api.github.com | H:domain | N:DNS lookup | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Resolve-DnsName api.github.com | Select-Object Name, Type, IPAddress | Format-Table\"}\n"
        "OBSERVATION: Name             Type IPAddress\n----             ---- ---------\napi.github.com   A    140.82.112.6\napi.github.com   AAAA 2606:50c0:8000::6\n"
        "ANSWER: `api.github.com` resolves to:\n\n| Type | IP |\n|------|----|\n| IPv4 (A) | 140.82.112.6 |\n| IPv6 (AAAA) | 2606:50c0:8000::6 |"),

    # 3899: multi-step: deploy preparation
    _mt(3899, "Prepare the project for deployment",
        "<|im_start|>assistant\n"
        "THOUGHT: G:deployment preparation | H:none | N:lint + test + build | T:shell S:1/3\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"ruff check sovereign_titan/ --fix -q\"}\n"
        "OBSERVATION: Fixed 3 errors\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: lint fixed | S:2/3 run full test suite\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pytest tests/ -x -q\"}\n"
        "OBSERVATION: 847 passed, 1 skipped in 43.1s\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: tests pass | S:3/3 check for uncommitted changes\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git status --short; git log --oneline -1\"}\n"
        "OBSERVATION:  M sovereign_titan/tools/web_search.py\nabc1234 Add anti-bleed prompts for reasoning/coding modes\n"
        "ANSWER: **Deployment checklist:**\n\n| Step | Status |\n|------|--------|\n| Lint (ruff) | Fixed 3 issues |\n| Tests | 847 passed |\n| Uncommitted | 1 file (web_search.py — from lint fix) |\n\nCommit the lint fix and you're ready to deploy.\n"
        "<|im_end|>"),
]
