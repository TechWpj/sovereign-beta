# Sovereign Titan — Session Log

> **How to use:** Tell Claude "read SESSION_LOG.md and pick up where we left off" at the start of a new session.

---

## Session: 2026-02-25 (Morning → ~11:05 AM)

### What We Did

#### 1. Built llama-cpp-python with HIP/ROCm (NOT Vulkan)
- **Problem:** llama-cpp-python was on the Vulkan backend. User explicitly requires AMD HIP/ROCm for the RX 7900 XT.
- **Fix:** Rebuilt using ROCm's clang compiler + Ninja generator. Created `C:\ROCm` junction to avoid spaces in path breaking CMAKE_ARGS.
- **Result:** All 3 GGUF specialist models load successfully on HIP. Created `CLAUDE.md` documenting HIP build requirements so future sessions never use Vulkan.

#### 2. Diagnosed broken Titan responses (3 root causes)
- **Problem:** "What time is it?" hallucinated a time. "Open notepad" returned system info. "Click on the start menu" gave text instructions instead of executing.
- **Root Cause 1 — TaskClassifier** (`sovereign_titan/routing/classifier.py`): Only ~12 tool_use patterns. Missed screen interaction, time/date queries, bare "open X" commands. Negative pattern for `^what` incorrectly penalized "what time is it?".
- **Root Cause 2 — API routing** (`sovereign_titan/api/server.py`): `fleet-tool` model name didn't match the `sovereign-titan-` prefix check, so it bypassed the ReAct agent.
- **Root Cause 3 — ReAct auto-correction** (`sovereign_titan/agents/react.py`): Model picked `system_map` instead of `system_control` for launch commands. No auto-correction existed.
- **Fix:** Expanded classifier to 30+ tool_use patterns, added `fleet-*` prefix handling in server.py, added auto-correction for system_map→system_control and screen_capture→screen_interact in react.py.
- **Commit:** `7ddba42`

#### 3. Fixed AppDiscovery fuzzy matching
- **Problem:** With cutoff=0.6, "calculator" resolved to `Locator.exe`, "spotify" to `mpnotify.exe`, "steam" to `ms-teams.exe`, etc. Completely wrong matches.
- **Fix** (`sovereign_titan/system/app_discovery.py`):
  - Added `_WELL_KNOWN_APPS` dict with guaranteed filesystem paths for ~25 common apps (notepad, calc, chrome, discord, spotify, steam, vlc, obs, blender, gimp, audacity, firefox, edge, terminal, powershell, vscode, word, excel, powerpoint, etc.)
  - Raised fuzzy matching cutoff from 0.6 → 0.8
  - Added substring matching step before fuzzy (catches partial names)
  - Added glob pattern support for apps installed in versioned directories
  - Added more aliases ("terminal" → "windows terminal", etc.)

#### 4. Fixed calculator infinite loop
- **Problem:** Model kept repeating `system_control(start_program, calc)` for 6 iterations, never outputting ANSWER.
- **Fix** (`sovereign_titan/agents/react.py`): After a successful `start_program`, inject a nudge message: "The program launched successfully. Now respond with ANSWER: confirming you opened {target}."
- **Result:** Now completes in 2 iterations.

#### 5. Fixed visual verification dumping screen noise into answers
- **Problem:** After launching a program, `_visual_verify_start_program()` called `desktop.analyze_screen()` and dumped the raw screen analysis into the model observation. Model parroted it verbatim — "The size of the image is 3840x2160 with RGB mode. The text found was about inference with Hugging Face..."
- **Fix** (`sovereign_titan/agents/react.py`): Rewrote `_visual_verify_start_program()` to use PowerShell `Get-Process` to detect new windows by title. Returns a clean one-liner like `"Verified: window 'Calculator' is now open."` instead of raw screen dumps. Removed the post-hoc regex stripping of simulation/vulkan text (no longer needed).
- **Result:** Clean answers like "I opened the calculator for you."

#### 6. Fixed underscore/space program name resolution
- **Problem:** Model sent "rsi_launcher" but KNOWN_APPS has "rsi launcher". Lookup failed.
- **Fix** (`sovereign_titan/tools/system_control.py`): `_resolve_program()` now tries underscore↔space variants when looking up KNOWN_APPS.
- **Commit (all items 3-6):** `51e9221`

### Test Results After All Fixes
| Query | Response | Status |
|-------|----------|--------|
| "Open the calculator" | "I opened the calculator for you." (2 iterations) | PASS |
| "What time is it?" | "Current time: 2026-02-25 11:03 AM (morning, Wednesday)" | PASS |
| "Open notepad" | "Notepad is now open." | PASS |
| "Open Chrome" | Clean confirmation | PASS |
| "TCP vs UDP?" | Direct knowledge answer, no tools used | PASS |
| All 119 unit tests | Passed | PASS |

### What Was Discussed But NOT Yet Done

#### Retraining the models
- Discussed whether the 3 specialist models need retraining after the code fixes.
- Decision: **Not yet.** The fixes are runtime code (classifier patterns, auto-correction, visual verification). The models work well enough with the nudge/correction layer.
- **However**, if the model keeps making mistakes the ReAct layer has to correct (e.g., picking system_map instead of system_control), retraining with more tool selection examples would help long-term.

#### Broader app launch testing
- User asked to "scan various pathways and test titan's ability to open them."
- We scanned 1,693 apps and fixed fuzzy matching, but only tested ~5 apps through the actual Titan API. More thorough end-to-end testing of app launching could be done.

#### Apps not found on this system
- Spotify, Steam, VLC, Blender, GIMP, Audacity, Firefox are NOT installed at expected paths on this machine. The `_WELL_KNOWN_APPS` entries for them exist but won't resolve until installed.

#### RSI Launcher path
- RSI Launcher resolved to `Sea of Conquest\Launcher.exe` instead of the actual RSI Launcher. The underscore fix helps name matching but the actual RSI Launcher path may need to be added to KNOWN_APPS manually if app discovery doesn't find it.

---

## Project Direction & Ideology

### What Sovereign Titan Is
A **fully local, autonomous AI operating system** running on consumer hardware (AMD RX 7900 XT, 20GB VRAM). Three fine-tuned specialist GGUF models:
- **tool_calling** (Qwen 2.5 3B) — routes to tools via ReAct agent
- **reasoning** (Phi-4-mini) — complex analysis and multi-step thinking
- **coding** (DeepSeek-Coder 1.3B) — code generation and debugging

### Core Principles
1. **Everything runs locally** — no cloud APIs, no external dependencies for inference
2. **AMD HIP/ROCm only** — never Vulkan, never CUDA. Built for the RX 7900 XT (gfx1100)
3. **Real computer control** — not simulation. The agent launches real programs, clicks real buttons, reads real screens
4. **19 tools** — web_search, web_fetch, code_execute, calculator, file_read/write/delete, shell, memory_search, system_map, screen_capture, audio_control, system_control, container_control, software_control, screen_interact, browser_interact, window_control, clipboard
5. **Dynamic app discovery** — scans Start Menu, Registry, PATH, common locations. 1,693 apps discovered on this system
6. **ReAct agent with planning** — THOUGHT→ACTION→OBSERVATION→ANSWER loop, max 8 iterations, visual verification, tool outcome memory, self-improvement engine

### Architecture (key files)
| File | Purpose |
|------|---------|
| `sovereign_titan/agents/react.py` | ReAct agent — core reasoning loop |
| `sovereign_titan/agents/prompts.py` | System prompts for all 3 specialists |
| `sovereign_titan/routing/classifier.py` | Routes queries to tool_use vs direct generation |
| `sovereign_titan/api/server.py` | FastAPI server, OpenAI-compatible endpoint |
| `sovereign_titan/cognitive/model_fleet.py` | Loads & manages the 3 GGUF models |
| `sovereign_titan/cognitive/model_nexus.py` | LlamaCppBackend wrapping llama-cpp-python |
| `sovereign_titan/tools/registry.py` | Tool registration (19 tools) |
| `sovereign_titan/tools/system_control.py` | Launch/kill programs, services, power control |
| `sovereign_titan/tools/screen_interact.py` | Click, type, scroll, drag, look at screen |
| `sovereign_titan/system/app_discovery.py` | Dynamic app finding with fuzzy matching |
| `sovereign_titan/cli/entry.py` | Bootstrap/wiring — connects all components |
| `sovereign_titan/finetuning/` | Training pipeline (data gen, augment, train, validate) |
| `finetuned_models/` | The 3 GGUF model files |
| `CLAUDE.md` | Project config — HIP/ROCm build rules, hardware info |

### How to Start the Server
```bash
cd /c/Users/treyd/OneDrive/Desktop/sovereign
python -m sovereign_titan --api --port 8000
```
- Web UI: http://localhost:8000/
- API: http://localhost:8000/v1/chat/completions
- Default model in web UI: `sovereign-titan-agent` (goes through ReAct agent)

### How to Test
```bash
# Unit tests
python -m pytest tests/ -v

# Quick API test
curl -s http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"sovereign-titan-agent","messages":[{"role":"user","content":"Open notepad"}],"max_tokens":512}'
```

### Git Info
- **Branch:** master
- **Remote:** https://github.com/TechWpj/sovereign.git
- **Latest commit:** `b3d6f64` — Fix model repetition loops and large tool output handling

---

## Session: 2026-02-25 (Afternoon ~3:30 PM → ~4:30 PM)

### What We Did

#### 7. Full build verification test — 9/9 API tests passed
- Restarted server, ran full test battery after all fixes from the morning session.
- **119/119 unit tests passed**
- **9/9 API integration tests passed**, all clean with no noise:

| # | Test | Response | Iterations | Status |
|---|------|----------|------------|--------|
| 1 | Open calculator | "I opened the calculator for you. It's now open." | 2 | PASS |
| 2 | What time is it? | "The current time is 2026-02-25 03:56 PM." | 2 | PASS |
| 3 | TCP vs UDP | Correct knowledge answer, no tools | 1 | PASS |
| 4 | Open notepad | "Notepad is now open." | 2 | PASS |
| 5 | Prime checker (coding) | Clean Python function | 1 | PASS |
| 6 | Open Chrome | "I opened Chrome." | 2 | PASS |
| 7 | Train math (reasoning) | ~5.7 hours calculation | 1 | PASS |
| 8 | Scroll down (screen) | "I scrolled down 5 clicks." | 2 | PASS |
| 9 | Open notepad (fleet-tool route) | "Notepad is now open." | 2 | PASS |

- All tool-use queries complete in exactly 2 iterations (action + answer), no loops.
- No simulation messages, no vulkan text, no screen noise in any answers.
- All 3 model routes working: tool_calling (ReAct agent), reasoning (direct), coding (direct).
- `fleet-tool` model name routing confirmed working.

### Current State
- **Server:** Not running (killed after testing)
- **All fixes committed and pushed:** `3494027`
- **Build is stable and fully tested**

#### 8. Fixed model repetition loops on large outputs (~4:00 PM → ~4:30 PM)
- **Problem:** Asking "What apps do I have installed?" caused the model to list apps then fall into a token repetition loop — "Discord" repeated 200+ times, or "Accelerate" repeated 100+ times.
- **Root Causes:**
  1. No `repeat_penalty` on the LlamaCppBackend — 3B models are prone to repetition without it
  2. `system_map` with `query_type=all` returned a massive raw JSON dump of everything (hardware, processes, services, software) — too much data for the model
  3. Tool results like `software` and `processes` returned raw JSON dicts instead of clean text
- **Fixes:**
  - Added `repeat_penalty=1.15` to `LlamaCppBackend.generate()` in `model_nexus.py`
  - Added `_truncate_observation()` in `react.py` — caps any tool observation at 2,000 chars with a helpful truncation message
  - Redirected `query_type=all` to return the human-readable summary instead of raw JSON in `system_tools.py`
  - Formatted `software` output as a bullet list (`"- AppName vVersion"`) and `processes` as top-30 with counts
  - Added system prompt hint to prefer specific query_types (`software`, `processes`, `displays`) over `all`
- **Result:** "What apps do I have installed?" → clean structured answer listing real apps (Discord, Steam, Spotify, Slack, VS Code, OBS, Office, etc.) with no repetition
- **Commit:** `b3d6f64`

### Current State
- **Server:** Running on port 8000 with all fixes
- **All fixes committed and pushed**
- **Build is stable — 119/119 unit tests pass**

### What Still Needs Doing
- Same items from morning session still apply (retraining discussion, broader app testing, RSI Launcher path)
- **Time query accuracy:** "What time is it?" sometimes returns wrong date (model hallucinates after reading system_map summary instead of using the time_context from its system prompt). Minor issue — could be fixed by adding a dedicated time tool or retraining
- See "What Was Discussed But NOT Yet Done" in the morning session above

---

## Prior Session Summary (before 2026-02-25)

### What was built
- Full Autonomous Computer Control plan implemented (14 files, 5 new, 9 modified)
- 5 new tools: screen_interact (expanded), browser_interact, window_control, clipboard, + app_discovery service
- 300 training examples generated across 8 categories (screen interaction, browser automation, window management, long-horizon workflows, error recovery, tool selection reasoning, clipboard ops, app discovery)
- Training data augmented, all 3 models fine-tuned, merged, converted to GGUF
- Validation scores: coding 94%, tool_calling 82%, reasoning 80%

### Known issues from prior session
- Reasoning model had memory allocation error on Vulkan backend (fixed by switching to HIP)
- User explicitly said "youre supposed to be using the amd hip not vulcan" — this led to the CLAUDE.md creation
