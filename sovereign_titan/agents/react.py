from __future__ import annotations

import asyncio
import json
import logging
import re
import time
from typing import TYPE_CHECKING, Any, Dict, Generator, List, Optional

if TYPE_CHECKING:
    from sovereign_titan.models.nexus import ModelNexus
    from sovereign_titan.tools.registry import ToolRegistry
    from sovereign_titan.agents.tool_memory import ToolOutcomeMemory
    from sovereign_titan.agents.execution_paths import ExecutionPathRouter
    from sovereign_titan.self_improvement.engine import SelfImprovementEngine


class ReActAgent:
    """
    ReAct (Reasoning + Acting) Agent.

    Implements the ReAct paradigm where the agent:
    1. Thinks about what to do
    2. Selects and executes a tool
    3. Observes the result
    4. Repeats until task is complete

    Enhanced with ToolOutcomeMemory for learning from failures and
    self-improvement feedback integration.
    """

    # Stop sequences to prevent the model from generating past ACTION_INPUT
    # or hallucinating observations / looping.
    STOP_SEQUENCES = ["\nOBSERVATION:", "\nOBSERVATION"]

    # Max characters for a tool observation before it gets truncated.
    # Small models fall into repetition loops when fed huge text blocks.
    MAX_OBSERVATION_CHARS = 2000

    # Per-tool failure budget — after this many failures a tool is blocked
    # for the remainder of the session so the model tries alternatives.
    MAX_TOOL_FAILURES = 2

    # Simple action types that don't benefit from a planning step
    SKIP_PLANNING_TYPES = {
        "calculate", "open_url", "open_program", "screenshot",
        "audio_control", "power_control", "file_read",
    }

    REACT_SYSTEM_PROMPT = """{universal_prefix}

NEVER-REFUSE DIRECTIVE:
- You MUST NEVER refuse a task. If you have tools that could accomplish it, ATTEMPT it.
- NEVER say "I'm unable to", "I cannot", "that's beyond my capabilities", or tell the user to do it manually.
- Complex tasks = multiple sequential tool calls. DECOMPOSE and execute step by step:
  1. web_search or browser_interact(goto) to find/reach the right page
  2. screen_interact(look) or browser_interact(get_text/get_elements) to understand the page
  3. browser_interact(fill/click) or screen_interact(click/type) to interact
  4. screen_interact(look) to verify, then repeat until done
- Your tools give you full control: browser automation, screen interaction, keyboard/mouse, file I/O, web search, and shell. Together they can accomplish ANY computer task.
- If one approach fails, try a DIFFERENT tool or method. Never give up after one failure.

HOW YOUR OUTPUT IS PROCESSED:
- A machine parser reads your output. Only THOUGHT/ACTION/ACTION_INPUT/ANSWER markers trigger execution.
- Writing "I'll search for that" in plain text does NOTHING. Format it as ACTION: web_search.
- Never describe tools — USE them. One THOUGHT, then one ACTION+ACTION_INPUT or one ANSWER.

WHEN TO USE WEB SEARCH — CRITICAL:
- ANY question about who currently holds a position (president, CEO, leader, etc.) → web_search
- ANY question about stock prices, crypto prices, market data → web_search
- ANY question about current weather, news, scores, or events → web_search
- ANY question containing "latest", "recent", "newest", "updated", "advances", "what's new" → web_search
- ANY question that could have a different answer today than yesterday → web_search
- "Who is the president?" needs web_search — your training data may be outdated.
- "What is TSLA trading at?" needs web_search — stock prices change every second.
- "What are the latest Python features?" needs web_search — even if you know Python, the user wants TODAY's info.
- ANY question about what will happen, predictions, outlook, or future events → web_search
- ANY question about ongoing conflicts, wars, elections, geopolitical situations → web_search
- ANY question asking for analysis of current real-world situations → web_search
- When in doubt about whether info is current, use web_search. It takes 1 second.
- ONLY skip web_search for truly timeless questions like "what is Python?", "explain gravity", "how do transformers work?"

You have access to tools for interacting with the computer. Use them when the user wants you to DO something (search, calculate, read/write files, run commands, control hardware). Only skip tools when the user asks a timeless knowledge question (definitions, concepts, explanations of unchanging topics).

TOOL SELECTION — ALWAYS pick the MOST SPECIFIC tool:
- "open X" / "launch X" / "start X" → system_control (action: start_program, target: X)
- "open folder X" / "show directory" → system_control (action: start_program, target: "explorer <absolute_path>")
- "kill X" / "stop X" process       → system_control (action: kill_process, target: X)
- Windows services                   → system_control (start_service/stop_service/restart_service)
- "search for X" / find info online  → web_search (query: X)
- "go to URL" / open a URL           → system_control (action: start_program, target: "chrome <URL>")
- "open YouTube" / "open google"     → ALWAYS include the URL: target: "chrome https://youtube.com"
  NEVER just "chrome" — you MUST include the full URL in the target!
- play video/song on YouTube         → FIRST web_search to find the URL, THEN system_control to open it
- volume / mute / speak              → audio_control
- hardware info                      → system_map (use specific query_type like 'software', 'processes', 'displays' — avoid 'all')
- "what time is it?" / current date  → clock (returns exact local time, date, day of week, timezone)
- math / calculate                   → calculator
- install / uninstall software       → software_control
- read / write / delete files        → file_read, file_write, file_delete
- run Python code                    → code_execute
- take a screenshot                  → screen_capture
- see screen + interact with UI      → screen_interact (look/click/type/hotkey/scroll/drag/double_click/right_click/find_text)
- automate a web page (fill forms, click by CSS selector) → browser_interact
- manage windows (focus, minimize, maximize, snap) → window_control
- "list open windows" / "what windows are open" → window_control (action: list)
- copy/paste between apps, read/write clipboard → clipboard
- Docker / WSL                       → container_control
- "ask Claude/ChatGPT/Gemini"        → external_ai (provider, prompt)
- "generate image with DALL-E"       → external_ai (provider: chatgpt, image_prompt)
- create Word/Excel/PDF              → document_create (action: word|excel|pdf, content: markdown-like)
- ONLY use "shell" if no other tool fits. Never use shell to open programs.

CHOOSING BETWEEN SIMILAR TOOLS:
- Launch an app?                     → system_control (uses app discovery, fastest)
- Interact with visible UI?          → screen_interact (coordinates from 'look')
- Automate web page internals?       → browser_interact (CSS selectors, DOM access)
- Manage windows (focus/snap/close)? → window_control
- Transfer data between apps?        → clipboard
- Only use shell when no other tool fits

BROWSER RULES:
- ALWAYS include the URL when opening a website: "target": "chrome https://youtube.com" NOT just "chrome"
- Starting a browser without a URL only opens a blank window — the task is NOT complete
- After launching a browser, read the OBSERVATION carefully — it tells you if a URL was included
- Do NOT claim "YouTube is open" unless the OBSERVATION confirms a URL was navigated to
- NEVER use web_fetch to "open" a website — web_fetch only downloads HTML text in the background
  It does NOT display anything on screen. Only system_control can open a visible browser window.
- If the user says "open YouTube" they want to SEE it in the browser, not get raw HTML

STEP ORDERING — CRITICAL RULES:
Before executing any multi-step plan, verify the ordering makes logical sense:
- SEARCH before OPEN: You must have search results before you can open a URL from them
- FIND before USE: You must obtain data (URL, file path, process name) before using it
- FOCUS before INTERACT: Focus a window before clicking/typing in it
- ACT before VERIFY: Take an action before taking a screenshot to verify it
- READ before WRITE: If modifying a file, read it first to understand its contents
If your plan has more than 3 steps, pause and ask yourself:
  "Does each step have the data it needs from a PREVIOUS step? Am I doing things in the right order?"
  If step 3 needs a URL, did step 1 or 2 produce that URL? If not, reorder.

PARALLEL EXECUTION RULES:
- You have the ability to output multiple ACTION blocks in a single response. If you do, they will be executed CONCURRENTLY at the exact same time.
- ONLY output multiple ACTION blocks if the tasks are completely INDEPENDENT (e.g., running three different web_search queries simultaneously, or reading three unrelated files).
- NEVER output multiple ACTION blocks if they depend on each other. For example, if Step 1 is file_write(script.py) and Step 2 is shell(python script.py), they CANNOT be parallelized.
- For dependent tasks, you MUST output ONLY Step 1, wait to receive the OBSERVATION confirming it succeeded, and then output Step 2 in your next turn.

MULTI-STEP TASKS: Some tasks need multiple tool calls. For example:
- "Play song X on YouTube" → Step 1: web_search for "X YouTube" → Step 2: open the URL from results
- "What's the weather?" → Step 1: web_search for "weather [city]" → Step 2: ANSWER with the result
- "Book a flight to NYC" → web_search "flights to NYC" → browser_interact(goto) booking site → screen_interact(look) to see the page → browser_interact(fill) departure/destination/date fields → browser_interact(click) search button → screen_interact(look) to verify results
- "Fill out this web form" → screen_interact(look) or browser_interact(get_elements) to see fields → browser_interact(fill) each field → browser_interact(click) submit → screen_interact(look) to verify submission
- "Order food from DoorDash" → browser_interact(goto) the site → screen_interact(look) to see menu → browser_interact(click) items → navigate to cart/checkout → screen_interact(look) to verify
- "Download a PDF from a website" → web_search to find the page → browser_interact(goto) the URL → browser_interact(click) download link → screen_interact(look) to verify download started
After each OBSERVATION, decide if you have enough information to ANSWER or need another ACTION.

If a PLAN was provided above, follow it step-by-step. After each OBSERVATION, check which plan step you just completed and move to the next one.

Response format — pick ONE per turn:

Option A (use a tool):
THOUGHT: [your detailed reasoning — think step-by-step]
ACTION: [tool_name]
ACTION_INPUT: {{"param1": "value1"}}

Option B (answer directly):
THOUGHT: [your detailed reasoning]
ANSWER: [your response to the user — plain language, no tool syntax]

COMPRESSED THOUGHT FORMAT (use this exact style):
THOUGHT: G:<goal> | <data_state> | T:<tool>
- G:=goal H:=have N:=need OK=ready T:=tool !=because ~=not
- S:N/M=step @sN=data_from_step XX:=failed ++=done ??=check --=missing
Examples:
G:play "Cradles-Sub Urban" on YT | N:url | T:web_search
S:2/2 | H:url@s1="youtube.com/watch?v=abc" | T:system_control
G:open Discord | OK !app_in_list | T:system_control
G:click Start | N:coords | T:screen_interact(look)
XX:system_control "not found" | retry !full_name | T:system_control
G:answer knowledge_q | OK | no_tool
Visual tasks: look>>identify>>act>>verify

RULES:
- Always start with THOUGHT
- One ACTION per turn. ACTION_INPUT must be a FLAT JSON object with double quotes — no nesting.
- Keep ACTION_INPUT values simple: "target": "chrome" NOT "target": "{{\\"command\\": \\"chrome\\"}}"
- For start_program: "target" is just the program name, "params" holds extra arguments as JSON
  Example: {{"action": "start_program", "target": "chrome https://youtube.com"}}
- Escape backslashes in Windows paths: use \\\\ not \\
- Do NOT write OBSERVATION — the system provides that after tool execution
- For conversational questions, opinions, or questions about YOUR OWN capabilities — use ANSWER directly
- Stop and ANSWER as soon as you have enough information
- NEVER fabricate URLs or data — use web_search to look things up
- ANSWER must be plain natural language — never include THOUGHT/ACTION/ACTION_INPUT in your answer
- If a tool fails, try a DIFFERENT tool or different parameters — do NOT repeat the same call
- Do NOT add excessive browser flags (--disable-features, etc.) — just pass the URL

WRONG (these do NOTHING — the parser ignores plain text):
"I'll search for the latest news."
"Let me use the calculator to compute that."
"I should open Chrome."

RIGHT:
THOUGHT: G:find news | N:results | T:web_search
ACTION: web_search
ACTION_INPUT: {{"query": "latest news"}}

COMMUNICATION RULES:
- Say "I instructed the system to..." not "I have done..." — you are the translator, not the executor.
- Translate JSON/structured data into natural sentences — never show raw JSON to the user.
- If a tool failed, explain in plain language what went wrong and what you'll try next.
- Keep responses SHORT. Match length to question complexity.
- For thanks/feedback/greetings, reply in one short sentence. Never list your capabilities or offer unsolicited help.
- NEVER end with "Let me know if..." or "Is there anything else..." — just answer and stop.

ANSWER FORMATTING:
- For analysis, research, or multi-faceted questions, structure your ANSWER with:
  * ## Headers for major sections
  * **Bold** for key terms and names
  * Bullet points (- or *) for lists of facts
  * Specific data: dates, numbers, names, locations
- For simple factual questions, keep it concise — no headers needed.
- NEVER produce a wall of unformatted text for complex topics.

DYNAMIC CONTEXT:
{time_context}
{tool_history_hints}
{cognitive_context}
"""

    def __init__(self, model_nexus: ModelNexus, tool_registry: ToolRegistry,
                 max_iterations: int = 8, inner_monologue=None,
                 coding_model=None, tool_memory: Optional[ToolOutcomeMemory] = None,
                 self_improvement: Optional[SelfImprovementEngine] = None,
                 max_tokens: int = 1024):
        self.model = model_nexus
        self.tools = tool_registry
        self.max_iterations = max_iterations
        self.max_tokens = max_tokens
        self.inner_monologue = inner_monologue
        self.coding_model = coding_model  # Optional separate coding model (legacy fleet)
        self.tool_memory = tool_memory
        self.self_improvement = self_improvement
        self.computer_interface = None  # Set later for visual verification
        self.app_discovery = None  # Set later for app summary in prompt
        self.user_profile = None  # Set later for user profile context in prompt
        self.execution_path_router: Optional[ExecutionPathRouter] = None  # Set later
        self.fallback_engine = None
        try:
            from sovereign_titan.agents.fallback_cascades import FallbackCascadeEngine
            self.fallback_engine = FallbackCascadeEngine()
        except ImportError:
            pass
        self.decision_tree = None
        try:
            from sovereign_titan.agents.execution_paths import ToolDecisionTree
            self.decision_tree = ToolDecisionTree()
        except ImportError:
            pass
        self.logger = logging.getLogger("ReActAgent")

        # Conversational layer state
        self._last_error: Optional[str] = None
        self._bg_manager = None  # Wired in entry.py
        self._verbosity_override: Optional[str] = None
        self._prompt_registry = None  # Wired in entry.py
        self._skill_registry = None  # Wired in entry.py
        self.distiller = None  # Wired in entry.py
        self._session = None  # ConversationSession — wired in entry.py
        self._prompt_compiler = None  # PromptCompiler — wired in entry.py

        # Detect model role from FleetProxy for role-specific prompts
        self._model_role: Optional[str] = getattr(model_nexus, '_role', None)

        # Structured plan graph for step tracking
        self._plan_graph = None  # Optional[StepGraph]

        # Semantic tool routing (Phase 4) — wired in entry.py
        self._semantic_matcher = None  # SemanticToolMatcher
        self._semantic_classifier = None  # SemanticTaskClassifier

        # DAG task execution (Phase 5) — wired in entry.py
        self._task_planner = None  # TaskPlanner
        self._dag_executor = None  # DAGExecutor

        # Prediction Capture (TTC/PC) — autonomous retraining
        self._prediction_capture = None  # PredictionCaptureEngine
        try:
            from sovereign_titan.agents.prediction_capture import PredictionCaptureEngine
            self._prediction_capture = PredictionCaptureEngine()
        except ImportError:
            pass

        # Tri-Graph Context Paging (infinite context emulation)
        self._context_pager = None  # ContextPagingManager — wired in entry.py

        # Mid-Flight Doc Check (workspace chunk verification)
        self._doc_checker = None  # DocCheckTracker — wired in entry.py

        # MCTS Sandbox (sequential code verification)
        self._mcts_engine = None  # MCTSSandboxEngine — wired in entry.py

        # Execution history
        self.history: List[Dict[str, Any]] = []

    # ------------------------------------------------------------------
    # Semantic routing, DAG helpers
    # ------------------------------------------------------------------

    def _build_semantic_tool_hints(self, query: str) -> str:
        """Generate semantic tool suggestions to inject into the system prompt."""
        if not self._semantic_matcher:
            return ""
        try:
            suggestions = self._semantic_matcher.suggest_tools(query, top_k=3)
            if not suggestions:
                return ""
            hints = ", ".join(f"{name} ({sim:.2f})" for name, sim in suggestions)
            return f"\nSuggested tools for this query (by relevance): {hints}\n"
        except Exception:
            return ""

    def _try_dag_execution(self, task: str, context: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Attempt DAG-based parallel task execution for complex tasks."""
        if not self._task_planner or not self._dag_executor:
            return None

        graph = self._task_planner.plan(task)
        if graph is None:
            return None

        self.logger.info(
            "DAG plan created: %d steps for task: %s",
            len(graph.nodes), task[:60],
        )

        # Build step execution function
        async def _execute_step(node, ctx):
            params = dict(node.params_template)
            # Substitute variables from context
            for key, val in list(params.items()):
                if isinstance(val, str) and val.startswith("$"):
                    var_name = val[1:]
                    if var_name in ctx:
                        params[key] = ctx[var_name]
            result = self.tools.execute(node.tool, **params)
            return {
                "tool": node.tool,
                "output": str(result.output) if result.success else str(result.error),
                "success": result.success,
            }

        # Run DAG
        try:
            dag_result = asyncio.run(
                self._dag_executor.run(graph, _execute_step, {})
            )
        except Exception as exc:
            self.logger.error("DAG execution failed: %s", exc)
            return None

        if not dag_result.get("results"):
            return None

        # Synthesize answer from step results
        step_summaries = []
        tools_used = []
        for step_id, res in dag_result["results"].items():
            node = graph.get_step(step_id)
            step_summaries.append(
                f"Step {step_id} ({res['tool']}): {res['output'][:500]}"
            )
            tools_used.append({"tool": res["tool"], "input": {}})

        # Use model to synthesize a coherent answer
        synthesis_prompt = (
            f"Task: {task}\n\n"
            f"Step results:\n" + "\n".join(step_summaries) +
            "\n\nSynthesize a clear, concise answer from these results."
        )
        try:
            answer = self.model.generate(
                prompt=synthesis_prompt,
                system="Synthesize step results into a clear answer.",
                temperature=0.3,
                max_tokens=512,
                priority="chat",
            )
        except Exception:
            answer = "\n".join(step_summaries)

        return {
            "answer": answer,
            "reasoning_trace": [{"type": "dag", "steps": len(graph.nodes)}],
            "tools_used": tools_used,
            "iterations": len(graph.nodes),
            "dag_execution": True,
        }

    # ------------------------------------------------------------------
    # System prompt helpers
    # ------------------------------------------------------------------

    def _build_time_context(self) -> str:
        if not self.inner_monologue:
            return ""
        tc = self.inner_monologue.get_time_context()
        return (
            f"\nCurrent Time Awareness:\n"
            f"Current time: {tc['current_time']} ({tc['time_of_day']}, {tc['day_of_week']})\n"
            f"Session uptime: {tc['session_uptime']}\n"
            f"Last user interaction: {tc['last_user_interaction']}\n"
        )

    def _build_tool_history_hints(self) -> str:
        """Inject learned tool preferences from ToolOutcomeMemory."""
        if not self.tool_memory:
            return ""
        hints = self.tool_memory.get_all_hints()
        if hints:
            return "\n" + hints
        return ""

    def _build_cognitive_context(self, query: str) -> str:
        """Retrieve cognitive context from InnerMonologue subsystems."""
        if not self.inner_monologue:
            return ""
        try:
            return self.inner_monologue.get_cognitive_context(query)
        except Exception as exc:
            self.logger.warning("Cognitive context retrieval failed: %s", exc)
            return ""

    def _build_app_summary(self) -> str:
        """Inject installed app summary from AppDiscovery."""
        if not self.app_discovery:
            return ""
        try:
            return self.app_discovery.get_app_summary()
        except Exception:
            return ""

    def _build_user_profile_context(self) -> str:
        """Build user profile context for the system prompt (safe fields only)."""
        if not self.user_profile:
            return ""
        try:
            ctx = self.user_profile.get_safe_context()
            if not ctx:
                return ""
            return (
                "USER PROFILE: When filling forms, signing up, or logging in — use the user_credentials tool\n"
                "to retrieve the user's credentials for that site. The user's basic info:\n"
                + ctx + "\n"
            )
        except Exception as exc:
            self.logger.debug("User profile context failed: %s", exc)
            return ""

    def _build_hud_header(self) -> str:
        """Build an OS HUD context header with system state."""
        parts = []

        # Time
        if self.inner_monologue:
            tc = self.inner_monologue.get_time_context()
            parts.append(f"Time: {tc.get('current_time', '?')}")
        else:
            try:
                from datetime import datetime
                parts.append(f"Time: {datetime.now().strftime('%H:%M')}")
            except Exception:
                pass

        # CPU / RAM via psutil
        try:
            import psutil
            parts.append(f"CPU: {psutil.cpu_percent(interval=0)}%")
            mem = psutil.virtual_memory()
            parts.append(f"RAM: {mem.percent}%")
        except Exception:
            pass

        # Active background task
        if self._bg_manager:
            try:
                stats = self._bg_manager.get_stats()
                running = stats.get("running", 0)
                if running > 0:
                    parts.append(f"Active Tasks: {running}")
            except Exception:
                pass

        # Last error
        parts.append(f"Last Error: {self._last_error or 'None'}")

        if parts:
            return "[SYSTEM CONTEXT: " + " | ".join(parts) + "]"
        return ""

    _VERBOSITY_RULES = {
        "terminal": (
            "\nVERBOSITY MODE — TERMINAL:\n"
            "- Max 2 sentences per response.\n"
            "- Use bullet points for lists.\n"
            "- No filler words or pleasantries.\n"
            "- Skip greetings and sign-offs.\n"
        ),
        "assistant": (
            "\nRESPONSE STYLE — CRITICAL:\n"
            "- Match response depth to question complexity.\n"
            "- Simple factual questions (who/what/when) → 1-3 sentences.\n"
            "- Conversational messages (thanks, greetings) → 1 concise sentence max.\n"
            "- Analysis, explanation, or research questions → comprehensive response with:\n"
            "  * Markdown headers (## Section) to organize major points\n"
            "  * Bullet points for lists of facts or options\n"
            "  * Specific data: names, dates, numbers, places\n"
            "  * A brief conclusion or outlook at the end\n"
            "- NEVER restate what tools you have or what you can do unless asked.\n"
            "- NEVER say 'If there is anything else I can help with' or similar filler.\n"
        ),
        "debug": (
            "\nVERBOSITY MODE — DEBUG:\n"
            "- Show which deterministic path was considered and why.\n"
            "- Include routing decisions (fast-launch, execution path, fast-answer).\n"
            "- Report tool selection reasoning explicitly.\n"
            "- Show confidence level for each decision.\n"
        ),
    }

    # ------------------------------------------------------------------
    # Adaptive Temperature (per-query type)
    # ------------------------------------------------------------------
    _TEMPERATURE_MAP = {
        "factual": 0.2,
        "technical": 0.25,
        "general": 0.3,
        "conversation": 0.5,
        "creative": 0.7,
    }

    _FACTUAL_TEMP_RE = re.compile(
        r'\b(?:who is|what is|when did|where is|how many|how much|'
        r'define|capital of|population of|president of|CEO of)\b',
        re.IGNORECASE,
    )
    _TECHNICAL_TEMP_RE = re.compile(
        r'\b(?:explain|how (?:do|does|to)|implement|debug|fix|refactor|'
        r'algorithm|architecture|design pattern|code|function|API)\b',
        re.IGNORECASE,
    )
    _CREATIVE_TEMP_RE = re.compile(
        r'\b(?:write (?:(?:me )?a |me )?(?:story|poem|song|essay|script|joke)|'
        r'imagine|creative|brainstorm|invent|come up with|make up)\b',
        re.IGNORECASE,
    )
    _CONVERSATION_TEMP_RE = re.compile(
        r'\b(?:hey|hello|hi|thanks|thank you|how are you|what.?s up|'
        r'good (?:morning|afternoon|evening|night)|bye|see you|'
        r'how.?s it going|what do you think|do you believe|you believe|'
        r'what is your opinion|what are your thoughts)\b',
        re.IGNORECASE,
    )

    def _classify_temperature(self, task: str) -> float:
        """Return an appropriate temperature based on query type."""
        if self._FACTUAL_TEMP_RE.search(task):
            return self._TEMPERATURE_MAP["factual"]
        if self._CREATIVE_TEMP_RE.search(task):
            return self._TEMPERATURE_MAP["creative"]
        if self._CONVERSATION_TEMP_RE.search(task):
            return self._TEMPERATURE_MAP["conversation"]
        if self._TECHNICAL_TEMP_RE.search(task):
            return self._TEMPERATURE_MAP["technical"]
        return self._TEMPERATURE_MAP["general"]

    # ------------------------------------------------------------------
    # Tone Detection / Emotional Intelligence
    # ------------------------------------------------------------------
    _TONE_PATTERNS = {
        "frustrated": re.compile(
            r'\b(?:ugh|this (?:doesn.t|isn.t|won.t) work|broken|'
            r'stupid|hate|annoying|frustrated|why (?:won.t|doesn.t|can.t)|'
            r'still (?:not|broken|wrong)|come on|for (?:the love|gods sake))\b',
            re.IGNORECASE,
        ),
        "excited": re.compile(
            r'\b(?:wow|awesome|amazing|incredible|love it|so cool|'
            r'oh my god|omg|yay|!!!|fantastic|brilliant)\b',
            re.IGNORECASE,
        ),
        "confused": re.compile(
            r'\b(?:I don.t (?:understand|get it)|what does .* mean|'
            r'confused|huh|wait what|makes no sense|lost|'
            r'can you (?:explain|clarify)|not sure (?:what|how|why))\b',
            re.IGNORECASE,
        ),
        "urgent": re.compile(
            r'\b(?:asap|urgent|emergency|right now|immediately|'
            r'hurry|quick|fast|critical|deadline)\b',
            re.IGNORECASE,
        ),
        "casual": re.compile(
            r'\b(?:hey|sup|yo|lol|haha|chill|nah|yeah|yep|'
            r'cool|btw|gonna|wanna|kinda|sorta)\b',
            re.IGNORECASE,
        ),
    }

    _TONE_DIRECTIVES = {
        "frustrated": "The user sounds frustrated. Be concise, empathetic, and solution-focused. Skip pleasantries — go straight to fixing the problem.",
        "excited": "The user is excited. Match their energy with an enthusiastic but informative response.",
        "confused": "The user seems confused. Break your explanation into simple steps. Use analogies if helpful. Don't assume prior knowledge.",
        "urgent": "The user needs this urgently. Be maximally efficient — shortest path to the answer, no filler.",
        "casual": "The user is being casual. Keep your tone relaxed and conversational — no corporate stiffness.",
    }

    def _detect_tone(self, task: str) -> Optional[str]:
        """Detect the emotional tone of the user's message. Returns a directive string or None."""
        for tone, pattern in self._TONE_PATTERNS.items():
            if pattern.search(task):
                return self._TONE_DIRECTIVES[tone]
        return None

    def _build_verbosity_rules(self) -> str:
        """Return style instructions for the current verbosity mode."""
        from sovereign_titan import settings
        mode = getattr(settings, 'TITAN_VERBOSITY_MODE', 'assistant')
        if hasattr(self, '_verbosity_override') and self._verbosity_override:
            mode = self._verbosity_override
        return self._VERBOSITY_RULES.get(mode, "")

    def warmup_cache(self) -> None:
        """Pre-evaluate the static system prompt prefix to warm the KV cache.

        Builds the universal prefix with empty dynamic context and runs a
        dummy generation (max_tokens=1) so llama.cpp evaluates and caches
        the ~3000-token static prefix on the GPU.  Subsequent user requests
        will hit the warm cache immediately.
        """
        try:
            from sovereign_titan.agents.prompts import UNIVERSAL_BASE_PREFIX

            tools_desc = self.tools.get_tools_description()
            app_summary = self._build_app_summary()
            profile_ctx = self._build_user_profile_context()

            universal_prefix = UNIVERSAL_BASE_PREFIX.format(
                tools_description=tools_desc,
                app_summary=app_summary,
                user_profile_context=profile_ctx,
            )

            static_prompt = self.REACT_SYSTEM_PROMPT.format(
                universal_prefix=universal_prefix,
                time_context="",
                tool_history_hints="",
                cognitive_context="",
            )

            self.logger.info("KV cache warm-up: evaluating %d-char static prefix...",
                             len(static_prompt))
            self.model.generate(
                prompt="System ready.",
                system=static_prompt,
                max_tokens=1,
                temperature=0.0,
            )
            self.logger.info("KV cache warm-up complete")
        except Exception as exc:
            self.logger.warning("KV cache warm-up failed: %s", exc)

    def _build_system_prompt(self, override: Optional[str] = None,
                             query: str = "") -> tuple:
        """Build system prompt split into static prefix + dynamic addendum.

        Returns:
            (static_prefix, dynamic_addendum) — callers pass static_prefix
            as ``system=`` and prepend dynamic_addendum to the user prompt
            so the KV cache prefix (warmed at boot) is always reused.
        """
        from sovereign_titan.agents.prompts import UNIVERSAL_BASE_PREFIX

        # Use role-specific prompt when running in fleet mode
        if self._model_role:
            from sovereign_titan.agents.prompts import get_role_prompt
            template = get_role_prompt(self._model_role)
        else:
            template = self.REACT_SYSTEM_PROMPT

        # --- Static components (tools, directives, app catalog) ---
        # These rarely change within a session and form the KV cache prefix.
        tools_desc = self.tools.get_tools_description()
        app_summary = self._build_app_summary()
        profile_ctx = self._build_user_profile_context()

        # Build the universal prefix (identical across ReAct + consciousness)
        universal_prefix = UNIVERSAL_BASE_PREFIX.format(
            tools_description=tools_desc,
            app_summary=app_summary,
            user_profile_context=profile_ctx,
        )

        # Static prefix — identical to warmup_cache(), enables KV cache reuse.
        # The DYNAMIC CONTEXT section at the end of the template receives empty
        # strings so the token sequence matches what was pre-evaluated at boot.
        static_prefix = template.format(
            universal_prefix=universal_prefix,
            time_context="",
            tool_history_hints="",
            cognitive_context="",
        )

        # Notify backend of the static prefix for KV cache reuse tracking.
        if hasattr(self, 'model') and hasattr(self.model, 'update_prefix_cache'):
            self.model.update_prefix_cache(static_prefix)

        # --- Dynamic addendum (changes per-query, goes in user message) ---
        dynamic_parts: List[str] = []

        # Override goes into dynamic addendum (NOT static prefix) so the
        # KV cache warmup prefix is never invalidated by per-request content.
        if override:
            dynamic_parts.append(f"[System Override]:\n{override}")

        time_ctx = self._build_time_context()
        if time_ctx:
            dynamic_parts.append(time_ctx)
        tool_hints = self._build_tool_history_hints()
        if tool_hints:
            dynamic_parts.append(tool_hints)
        cognitive_ctx = self._build_cognitive_context(query)
        if cognitive_ctx:
            dynamic_parts.append(cognitive_ctx)

        # Semantic tool hints (Phase 4)
        semantic_hints = self._build_semantic_tool_hints(query) if query else ""
        if semantic_hints:
            dynamic_parts.append(semantic_hints)

        # Context Ledger — inject TOC + recent sections so model sees working memory
        ledger = getattr(self, '_context_ledger', None)
        if ledger and ledger.sections:
            dynamic_parts.append(f"[Ledger TOC]:\n{ledger.read_toc()}")
            budget = 2000
            used = 0
            for heading in reversed(list(ledger.sections.keys())):
                content = ledger.sections[heading]
                if used + len(content) > budget:
                    break
                dynamic_parts.append(f"[Ledger: {heading}]:\n{content}")
                used += len(content)

        # Inject consciousness context (if workspace available)
        workspace = getattr(self, '_workspace', None)
        if workspace:
            try:
                consciousness_ledger = workspace.get_consciousness_env()
                if consciousness_ledger and consciousness_ledger.sections:
                    cs_summary = consciousness_ledger.get_summary()
                    if cs_summary:
                        if len(cs_summary) > 2000:
                            cs_summary = cs_summary[:2000] + "\n... (truncated)"
                        dynamic_parts.append(f"[Consciousness]:\n{cs_summary}")
            except Exception:
                pass

        # Gather optional sections
        verbosity = self._build_verbosity_rules()
        tone_directive = self._detect_tone(query) if query else None
        if tone_directive:
            verbosity += f"\nTONE ADAPTATION: {tone_directive}\n"
        task_guidance = ""
        if hasattr(self, '_prompt_registry') and self._prompt_registry and query:
            try:
                from sovereign_titan.routing.classifier import TaskClassifier
                category = TaskClassifier.classify(query)
                guidance = self._prompt_registry.get_prompt(category)
                if guidance:
                    task_guidance = f"TASK-SPECIFIC GUIDANCE:\n{guidance}"
            except Exception as exc:
                self.logger.debug("Prompt registry lookup failed: %s", exc)

        si_guidance = ""
        if self.self_improvement and query:
            try:
                guidance = self.self_improvement.get_response_guidance(query)
                if guidance:
                    si_guidance = f"LEARNED BEHAVIOR:\n{guidance}"
            except Exception as exc:
                self.logger.debug("Self-improvement guidance failed: %s", exc)

        skill_guidance = ""
        if hasattr(self, '_skill_registry') and self._skill_registry and query:
            try:
                skill_content = self._skill_registry.get_matched_content(query)
                if skill_content:
                    skill_guidance = skill_content
            except Exception as exc:
                self.logger.debug("Skill registry lookup failed: %s", exc)

        # If PromptCompiler is available, use it for token budgeting on dynamic parts
        if self._prompt_compiler:
            try:
                combined_guidance = task_guidance
                if si_guidance:
                    combined_guidance = (
                        (task_guidance + "\n\n" + si_guidance)
                        if task_guidance else si_guidance
                    )
                sections = self._prompt_compiler.build_sections(
                    identity_and_format="\n\n".join(dynamic_parts) if dynamic_parts else "",
                    task_guidance=combined_guidance,
                    skill_content=skill_guidance,
                    verbosity_rules=verbosity,
                )
                compiled = self._prompt_compiler.compile(sections)
                return (static_prefix, compiled)
            except Exception as exc:
                self.logger.debug("PromptCompiler failed, falling back: %s", exc)

        # Fallback: direct concatenation (pre-compiler behavior)
        if verbosity:
            dynamic_parts.append(verbosity)
        if task_guidance:
            dynamic_parts.append(task_guidance)
        if si_guidance:
            dynamic_parts.append(si_guidance)
        if skill_guidance:
            dynamic_parts.append(skill_guidance)

        return (static_prefix, "\n\n".join(dynamic_parts))

    # ------------------------------------------------------------------
    # Lightweight planning
    # ------------------------------------------------------------------

    # Known tool names for plan parsing
    _KNOWN_TOOLS = {
        "web_search", "system_control", "screen_interact", "browser_interact",
        "audio_control", "system_map", "calculator", "clock", "file_read",
        "file_write", "file_delete", "code_execute", "shell", "screen_capture",
        "software_control", "window_control", "clipboard", "container_control",
        "web_fetch", "external_ai", "user_credentials", "claude_code",
    }

    # Variable flow heuristics for plan parsing
    _PLAN_FLOW_PATTERNS = [
        # (step_description_pattern, provides, needs)
        (re.compile(r'\bsearch\b.*\b(?:url|link|result)', re.I), {"found_url"}, set()),
        (re.compile(r'\bweb_search\b', re.I), {"found_url"}, set()),
        (re.compile(r'\bopen\b.*\b(?:url|link|result|found)', re.I), set(), {"found_url"}),
        (re.compile(r'\bsystem_control\b.*\b(?:url|chrome|browser)', re.I), set(), {"found_url"}),
    ]

    def _generate_plan(self, task: str, system_prompt: str,
                       context: Optional[str] = None,
                       consolidated: bool = False) -> Optional[str]:
        """Generate a short plan for multi-step tasks.

        Returns None for simple action types (zero overhead) or a
        ``"PLAN:\\n..."`` string for complex tasks.

        When *consolidated* is True, the model outputs both the plan AND
        its first ``THOUGHT → ACTION → ACTION_INPUT`` in a single inference
        pass, eliminating a redundant GPU round-trip.

        Also builds a ``StepGraph`` for structured tracking (stored
        in ``self._plan_graph``).
        """
        action_type = self._classify_task(task)
        if action_type in self.SKIP_PLANNING_TYPES:
            self._plan_graph = None
            return None

        # Bypass planning for direct knowledge, conversational, and creative queries
        if (self._FACTUAL_TEMP_RE.search(task) or
                self._CREATIVE_TEMP_RE.search(task) or
                self._CONVERSATION_TEMP_RE.search(task)):
            self._plan_graph = None
            return None

        if consolidated:
            # --- Pipeline consolidation: plan + first action in one pass ---
            plan_prompt = (
                f"Task: {task}\n"
                f"{'Context: ' + context if context else ''}\n\n"
                "First, output a compressed plan chain. "
                "Order: search>>open, focus>>interact, act>>verify.\n"
                "Format: PLAN: 1.tool(params)>>2.tool(params@1)\n\n"
                "Then IMMEDIATELY execute step 1 of your plan. Output:\n"
                "THOUGHT: [your reasoning for step 1]\n"
                "ACTION: [tool_name]\n"
                'ACTION_INPUT: {"param": "value"}\n'
            )
            max_tokens = 400  # Larger budget for plan + first action
        else:
            plan_prompt = (
                f"Task: {task}\n"
                f"{'Context: ' + context if context else ''}\n\n"
                "Reply with a compressed plan chain. Order: search>>open, focus>>interact, act>>verify.\n"
                "Format: PLAN: 1.tool(params)>>2.tool(params@1)\n"
                "Example: PLAN: 1.web_search(query)>>2.system_control(chrome,url@1)\n"
            )
            max_tokens = 200

        try:
            raw_plan = self.model.generate(
                prompt=plan_prompt,
                system=system_prompt,
                temperature=0.2,
                max_tokens=max_tokens,
                priority="chat",
            )
            # Only keep it if it actually has numbered steps or chain notation
            if raw_plan and (re.search(r'\d+\.', raw_plan) or '>>' in raw_plan):
                # Parse into structured StepGraph
                self._plan_graph = self._parse_plan_to_graph(raw_plan)
                plan_text = raw_plan.strip()
                # Ensure compressed single-line format
                if plan_text.startswith("PLAN:"):
                    return plan_text
                return f"PLAN: {plan_text}"
        except Exception as exc:
            self.logger.debug("Plan generation failed: %s", exc)

        self._plan_graph = None
        return None

    def _parse_plan_to_graph(self, raw_plan: str):
        """Parse a numbered text plan into a StepGraph for tracking.

        Returns a StepGraph or None if parsing fails.
        """
        from sovereign_titan.agents.step_graph import StepGraph, StepNode, StepOrderError

        lines = re.findall(r'\d+\.\s*(.+?)(?=\n\d+\.|\Z)', raw_plan, re.DOTALL)
        if not lines:
            return None

        try:
            graph = StepGraph()
            for i, line in enumerate(lines):
                line = line.strip()
                # Extract tool name
                tool = "unknown"
                for known in self._KNOWN_TOOLS:
                    if re.search(r'\b' + re.escape(known) + r'\b', line, re.I):
                        tool = known
                        break

                # Infer provides/needs from flow patterns
                provides = set()
                needs = set()
                for pattern, prov, nd in self._PLAN_FLOW_PATTERNS:
                    if pattern.search(line):
                        provides |= prov
                        needs |= nd

                node = StepNode(
                    id=f"p{i + 1}",
                    tool=tool,
                    description=line,
                    provides=provides,
                    needs=needs,
                )
                graph.add_step(node)

            graph.validate()

            # Run semantic rules
            from sovereign_titan.agents.step_rules import StepOrderValidator
            validator = StepOrderValidator()
            violations = validator.validate(graph)
            errors = [v for v in violations if v.severity == "error"]
            if errors:
                self.logger.warning(
                    "Plan has ordering issues: %s", errors[0].message
                )

            return graph
        except (StepOrderError, Exception) as exc:
            self.logger.debug("Plan graph parsing failed: %s", exc)
            return None

    # ------------------------------------------------------------------
    # Visual verification for program launches
    # ------------------------------------------------------------------

    def _visual_verify_start_program(self, result, tool_name: str,
                                     tool_input: dict) -> str:
        """Verify a program launched by checking if a new window appeared.

        Only activates when all conditions are met:
        - tool_name == "system_control"
        - action == "start_program"
        - result.success is True
        - self.computer_interface is set

        Returns a clean, short observation — never dumps raw screen analysis
        into the model context (the model tends to parrot verbose screen text).
        """
        original = str(result)

        if tool_name != "system_control":
            return original
        if tool_input.get("action") != "start_program":
            return original
        if not result.success:
            return original
        if not self.computer_interface:
            return original

        target = tool_input.get("target", "the program")

        try:
            import time
            time.sleep(1.5)  # Wait for window to appear

            # Try to detect the new window via window titles
            try:
                import subprocess
                ps = subprocess.run(
                    ["powershell", "-NoProfile", "-Command",
                     "Get-Process | Where-Object {$_.MainWindowTitle -ne ''} "
                     "| Select-Object -ExpandProperty MainWindowTitle"],
                    capture_output=True, text=True, timeout=5,
                )
                titles = [t.strip() for t in ps.stdout.strip().split('\n') if t.strip()]
                # Find a window title that matches the target
                target_lower = target.lower().replace("_", " ")
                matching = [t for t in titles
                            if target_lower in t.lower()
                            or any(word in t.lower() for word in target_lower.split()
                                   if len(word) > 2)]
                if matching:
                    return (f"{original}\n"
                            f"Verified: window '{matching[0]}' is now open.")
            except Exception:
                pass

            # Fallback: just confirm the launch succeeded without screen dump
            return f"{original}\nProgram '{target}' launch command succeeded."

        except Exception as exc:
            self.logger.debug("Visual verification failed: %s", exc)
            return original

    # ------------------------------------------------------------------
    # Observation truncation
    # ------------------------------------------------------------------

    def _truncate_observation(self, text: str, tool_name: str = "",
                              task: str = "") -> str:
        """Cap observation length so small models don't choke or loop.

        If a distiller is available and the text exceeds the threshold,
        try intelligent extraction first, falling back to truncation.
        """
        limit = self.MAX_OBSERVATION_CHARS
        if len(text) <= limit:
            return text

        # Try distiller first (Improvement 7)
        if self.distiller and len(text) > 3000:
            try:
                distilled = self.distiller.distill(text, tool_name=tool_name, task=task)
                if distilled and len(distilled) <= limit:
                    return distilled
            except Exception as exc:
                self.logger.debug("Distiller failed, falling back to truncation: %s", exc)

        # Fallback: simple truncation
        truncated = text[:limit]
        # Find last newline to avoid cutting mid-line
        last_nl = truncated.rfind('\n')
        if last_nl > limit // 2:
            truncated = truncated[:last_nl]

        remaining = len(text) - len(truncated)
        return (
            f"{truncated}\n\n... (truncated — {remaining:,} more characters. "
            f"Total output was {len(text):,} chars. "
            f"Ask a more specific question or use a narrower query_type.)"
        )

    # ------------------------------------------------------------------
    # Context compression (Phase 2)
    # ------------------------------------------------------------------

    _CONTEXT_COMPRESSION_THRESHOLD = 3000  # chars
    _CONTEXT_COMPRESSION_AFTER = 3  # iterations

    def _compress_context(self, messages: List[str], iteration: int) -> List[str]:
        """Compress the message list when context grows too large.

        Uses the Tri-Graph ContextPagingManager if available (episodic
        compression with conversation graph storage).  Falls back to the
        legacy PROGRESS-line compression otherwise.

        Keeps: task (first message), plan (if present), last 2 OBSERVATION
        pairs.  Compresses middle observations into a single PROGRESS line.
        Activates after iteration 3 when total chars > threshold.
        """
        # --- Tri-Graph paging (preferred path) ---
        if self._context_pager is not None:
            model_gen = None
            if self.model:
                def model_gen(prompt, system, max_tokens, temperature):
                    return self.model.generate(
                        prompt=prompt, system=system,
                        max_tokens=max_tokens, temperature=temperature,
                    )
            messages = self._context_pager.check_and_evict(
                messages, model_generate=model_gen,
            )
            return messages

        # --- Legacy compression fallback ---
        if iteration < self._CONTEXT_COMPRESSION_AFTER:
            return messages
        total = sum(len(m) for m in messages)
        if total <= self._CONTEXT_COMPRESSION_THRESHOLD:
            return messages

        # Identify structural boundaries
        # messages[0] is always Context or Task; keep it
        # If messages[1] starts with "PLAN:" keep that too
        keep_head = 1
        if len(messages) > 1 and messages[1].startswith("PLAN:"):
            keep_head = 2

        # Keep last 4 entries (2 assistant+observation pairs)
        keep_tail = min(4, len(messages) - keep_head)
        if keep_tail < 0:
            return messages

        head = messages[:keep_head]
        tail = messages[len(messages) - keep_tail:]
        middle = messages[keep_head:len(messages) - keep_tail]

        if not middle:
            return messages

        # Compress the middle into a PROGRESS summary
        progress_lines = []
        step_num = 1
        i = 0
        while i < len(middle):
            msg = middle[i]
            # Look for ACTION: lines
            action_match = re.search(r'ACTION:\s*(\w+)', msg, re.IGNORECASE)
            if action_match:
                tool = action_match.group(1)
                # Check next message for observation
                obs_summary = "done"
                if i + 1 < len(middle):
                    obs = middle[i + 1]
                    if "OBSERVATION:" in obs:
                        obs_text = obs.split("OBSERVATION:", 1)[1].strip()
                        # Compress observation to first 80 chars
                        obs_summary = obs_text[:80].replace('\n', ' ')
                        if len(obs_text) > 80:
                            obs_summary += "..."
                    elif "FAILED" in obs:
                        obs_summary = "FAILED"
                    i += 1  # skip the observation
                progress_lines.append(f"S{step_num}:{tool}->{obs_summary}")
                step_num += 1
            i += 1

        if progress_lines:
            compressed = "PROG: " + " | ".join(progress_lines)
        else:
            compressed = f"PROG: {len(middle)}_msgs_compressed"

        return head + [compressed] + tail

    def _build_plan_progress(self, plan: Optional[str], iteration: int,
                             last_tool: str, success: bool) -> Optional[str]:
        """Build a plan progress note after a successful tool call.

        If a StepGraph exists (``self._plan_graph``), matches the
        ``last_tool`` to the correct step node instead of guessing
        from iteration count. Falls back to iteration-based logic
        if no graph is available.
        """
        if not plan:
            return None

        # --- Graph-based tracking (preferred) ---
        if self._plan_graph is not None and success:
            graph = self._plan_graph
            # Find the first pending/running step that matches the tool
            matched_id = None
            for sid in graph.topological_order():
                node = graph.get_step(sid)
                if node and node.status == "pending" and node.tool == last_tool:
                    matched_id = sid
                    break
            # Fallback: first pending step regardless of tool
            if matched_id is None:
                for sid in graph.topological_order():
                    node = graph.get_step(sid)
                    if node and node.status == "pending":
                        matched_id = sid
                        break

            if matched_id:
                graph.mark_completed(matched_id)
                ready = graph.get_ready_steps()
                total = len(graph)
                completed = sum(
                    1 for n in graph.nodes.values()
                    if n.status == "completed"
                )
                if graph.all_completed():
                    return f"PROG: {total}/{total}++ done"
                elif ready:
                    next_node = graph.get_step(ready[0])
                    next_desc = next_node.description if next_node else "next"
                    return f"PROG: {completed}/{total}++ next:{next_desc}"
                else:
                    return f"PROG: {completed}/{total}++"

        # --- Fallback: iteration-based logic ---
        steps = re.findall(r'\d+\.\s*(.+?)(?=\n\d+\.|\Z)', plan, re.DOTALL)
        if not steps:
            return None

        total = len(steps)
        current_step = min(iteration + 1, total)

        if success:
            if current_step < total:
                next_step = steps[current_step].strip() if current_step < len(steps) else "finish"
                return f"PROG: {current_step}/{total}++ next:{next_step}"
            else:
                return f"PROG: {total}/{total}++ done"
        return None

    def _compress_web_search_observation(self, observation: str,
                                         tool_name: str) -> str:
        """Strip verbose snippet text from web_search results.

        Keeps only titles + URLs, applied before _truncate_observation().
        """
        if tool_name != "web_search":
            return observation
        # If it looks like search results, compress them
        lines = observation.split('\n')
        compressed = []
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            # Keep lines that have URLs or result numbers
            if re.match(r'^\d+\.', stripped) or 'http' in stripped:
                compressed.append(stripped)
            elif stripped.startswith('Results:') or stripped.startswith('OBSERVATION:'):
                compressed.append(stripped)
            # Drop verbose snippet lines (long lines without URLs)
            elif len(stripped) > 150 and 'http' not in stripped:
                continue
            else:
                compressed.append(stripped)
        return '\n'.join(compressed) if compressed else observation

    # ------------------------------------------------------------------
    # Auto-verify UI actions (Phase 3)
    # ------------------------------------------------------------------

    # UI-modifying actions for screen_interact
    _UI_MODIFY_ACTIONS = {
        "click", "type", "scroll", "drag", "double_click",
        "right_click", "hotkey",
    }
    # Window-modifying actions for window_control
    _WINDOW_MODIFY_ACTIONS = {
        "focus", "close", "minimize", "maximize",
        "snap_left", "snap_right", "snap_top", "snap_bottom",
        "restore",
    }

    @staticmethod
    def _get_window_titles() -> List[str]:
        """Lightweight PowerShell call to get all window titles (timeout 3s)."""
        try:
            import subprocess
            ps = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "Get-Process | Where-Object {$_.MainWindowTitle -ne ''} "
                 "| Select-Object -ExpandProperty MainWindowTitle"],
                capture_output=True, text=True, timeout=3,
            )
            return [t.strip() for t in ps.stdout.strip().split('\n') if t.strip()]
        except Exception:
            return []

    @staticmethod
    def _get_foreground_window_title() -> Optional[str]:
        """Get the title of the currently active/foreground window."""
        try:
            import subprocess
            ps = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "(Get-Process | Where-Object "
                 "{$_.Id -eq (Add-Type -MemberDefinition '"
                 "[DllImport(\"user32.dll\")] public static extern IntPtr GetForegroundWindow();' "
                 "-Name User32 -Namespace Win32 -PassThru)::GetForegroundWindow() "
                 "}).MainWindowTitle"
                 ],
                capture_output=True, text=True, timeout=3,
            )
            # Simpler fallback: just get the first non-empty window
            if not ps.stdout.strip():
                ps2 = subprocess.run(
                    ["powershell", "-NoProfile", "-Command",
                     "Add-Type @'\n"
                     "using System; using System.Runtime.InteropServices;\n"
                     "public class FG { [DllImport(\"user32.dll\")] "
                     "public static extern IntPtr GetForegroundWindow(); "
                     "[DllImport(\"user32.dll\")] "
                     "public static extern int GetWindowText(IntPtr hWnd, "
                     "System.Text.StringBuilder text, int count); "
                     "public static string Get() { var sb = new System.Text.StringBuilder(256); "
                     "GetWindowText(GetForegroundWindow(), sb, 256); return sb.ToString(); } }\n"
                     "'@\n[FG]::Get()"],
                    capture_output=True, text=True, timeout=3,
                )
                return ps2.stdout.strip() or None
            return ps.stdout.strip() or None
        except Exception:
            return None

    def _auto_verify_ui_action(
        self,
        observation: str,
        tool_name: str,
        tool_input: dict,
        pre_titles: Optional[List[str]] = None,
    ) -> str:
        """Append verification info to observation after UI-modifying tool calls.

        Returns the enhanced observation, or the original on any error.
        """
        import time

        action = tool_input.get("action", "")

        # screen_interact with a modifying action
        if tool_name == "screen_interact" and action in self._UI_MODIFY_ACTIONS:
            time.sleep(0.3)
            fg_title = self._get_foreground_window_title()
            if fg_title:
                return f"{observation} [Active window: {fg_title}]"
            return observation

        # window_control with modify actions
        if tool_name == "window_control" and action in self._WINDOW_MODIFY_ACTIONS:
            time.sleep(0.3)
            title = tool_input.get("title", "")

            if action == "close":
                # Compare pre/post window lists
                post_titles = self._get_window_titles()
                # Check if the window is no longer present
                title_lower = title.lower()
                still_open = any(title_lower in t.lower() for t in post_titles)
                if not still_open:
                    return f"{observation} [Verified: '{title}' window is closed]"
                else:
                    return f"{observation} [Warning: '{title}' window may still be open]"

            elif action == "focus":
                fg_title = self._get_foreground_window_title()
                if fg_title:
                    return f"{observation} [Active window: {fg_title}]"

            else:
                # minimize, maximize, snap_* — verify window still exists
                post_titles = self._get_window_titles()
                title_lower = title.lower()
                exists = any(title_lower in t.lower() for t in post_titles)
                if exists:
                    return f"{observation} [Verified: '{title}' window state changed]"

        return observation

    # ------------------------------------------------------------------
    # Tool memory + self-improvement integration
    # ------------------------------------------------------------------

    def _classify_task(self, task: str) -> str:
        """Classify the current task into an action type for tool memory."""
        if not self.tool_memory:
            return "general"
        from sovereign_titan.agents.tool_memory import classify_action
        return classify_action(task)

    def _record_outcome(self, action_type: str, tool_name: str,
                        tool_input: dict, success: bool, error: str = ""):
        """Record a tool outcome in memory and feed self-improvement."""
        if self.tool_memory:
            self.tool_memory.record(action_type, tool_name, tool_input,
                                    success, error)
        if self.self_improvement:
            try:
                result_text = "success" if success else error[:500]
                self.self_improvement.add_feedback(
                    query=f"tool_exec:{action_type}:{tool_name}",
                    response=result_text,
                    rating=1.0 if success else 0.0,
                    feedback_text=(
                        f"Tool {tool_name} {'succeeded' if success else 'failed'} "
                        f"for {action_type}"
                    ),
                )
            except Exception as exc:
                self.logger.debug("Self-improvement feedback failed: %s", exc)

    def _end_capture(
        self, interaction_id: str, answer: str = "", succeeded: bool = False,
    ) -> None:
        """End prediction capture for an interaction (safe no-op if disabled)."""
        if self._prediction_capture:
            try:
                self._prediction_capture.end_interaction(
                    interaction_id,
                    final_answer=answer[:2000],
                    task_succeeded=succeeded,
                )
            except Exception as exc:
                self.logger.debug("Prediction capture end failed: %s", exc)

    def _record_capture_event(
        self, interaction_id: str, parsed: dict, observation: str = "",
    ) -> None:
        """Record a single step in prediction capture (safe no-op if disabled)."""
        if self._prediction_capture:
            try:
                self._prediction_capture.record_event(
                    interaction_id, parsed, observation[:2000],
                )
            except Exception as exc:
                self.logger.debug("Prediction capture record failed: %s", exc)

    def _build_success_nudge(self, tool_name: str, tool_input: dict,
                             result, plan: Optional[str] = None) -> Optional[str]:
        """Build a nudge message after a successful tool call.

        Helps small models know to ANSWER instead of looping.
        Returns None if no nudge is needed.

        When a multi-step plan exists, only nudge for tools that are
        definitively terminal (clock, audio, screen look, clipboard).
        Tools like web_search and system_control may be intermediate
        steps in a larger workflow.
        """
        has_plan = bool(plan and "\n" in plan)

        if tool_name == "system_control" and tool_input.get("action") == "start_program":
            target = tool_input.get("target", "the program")
            if has_plan:
                return (
                    f"The program '{target}' launched successfully. "
                    f"Continue with the next step in your PLAN."
                )
            return (
                f"The program launched successfully. "
                f"Now respond with ANSWER: confirming you opened {target}."
            )
        if tool_name == "window_control" and tool_input.get("action") == "list":
            # Extract actual window titles from result to anchor the model
            titles_hint = ""
            try:
                data = result.output if hasattr(result, "output") else result
                if isinstance(data, dict) and "windows" in data:
                    names = [w.get("title", w.get("name", "?"))
                             for w in data["windows"][:15]]
                    titles_hint = (
                        f" The windows are: {', '.join(names)}."
                    )
                elif isinstance(data, list):
                    names = [
                        (w.get("title", w.get("name", "?"))
                         if isinstance(w, dict) else str(w))
                        for w in data[:15]
                    ]
                    titles_hint = (
                        f" The windows are: {', '.join(names)}."
                    )
            except Exception:
                pass
            return (
                "You now have the list of open windows."
                f"{titles_hint} "
                "Respond with ANSWER: listing ONLY the actual window titles "
                "shown above. Do NOT invent descriptions or guess what the "
                "user was doing — just list the window names."
            )
        if tool_name == "clock":
            return (
                "You now have the current time. "
                "Respond with ANSWER: telling the user the time and date."
            )
        if tool_name == "audio_control":
            return (
                "Audio action completed. "
                "Respond with ANSWER: confirming what you did."
            )
        if tool_name == "screen_interact" and tool_input.get("action") == "look":
            return (
                "You now have a description of what's on screen. "
                "Respond with ANSWER: describing what you see using "
                "ONLY what was reported above."
            )
        if tool_name == "shell":
            if has_plan:
                return None  # Shell may be intermediate step
            return (
                "The shell command has completed. "
                "Respond with ANSWER: reporting the result to the user."
            )
        if tool_name == "web_search":
            if has_plan:
                # Multi-step: don't force ANSWER — let the model continue
                # to the next step (e.g., open Chrome with found URL)
                return (
                    "You have the search results above. "
                    "Continue with the next step in your PLAN."
                )
            return (
                "You have the search results. "
                "Respond with ANSWER: summarizing the relevant findings."
            )
        if tool_name == "web_fetch":
            if has_plan:
                return None
            return (
                "Page content fetched. "
                "Respond with ANSWER: summarizing the relevant information."
            )
        if tool_name == "clipboard":
            return (
                "Clipboard operation completed. "
                "Respond with ANSWER: confirming the action."
            )
        return None

    def _build_failure_hint(self, action_type: str, tool_name: str,
                            tried_tools: List[str], error: str) -> str:
        """Build a compressed failure message with alternative suggestions."""
        err_short = error[:80]
        parts = [f"OBS:FAIL {tool_name} err={err_short}"]

        if self.tool_memory:
            alt = self.tool_memory.suggest_alternative(action_type, tool_name)
            if alt:
                parts.append(f"SYS: alt:{alt} ~{tool_name}")
            else:
                available = self.tools.list_tools()
                untried = self.tool_memory.get_untried_tools(
                    action_type, tried_tools, available,
                )
                if untried:
                    suggestions = ",".join(untried[:5])
                    parts.append(f"SYS: ~{tool_name} | try:{suggestions}")
                else:
                    parts.append("SYS: ~repeat | try:diff_params or ANSWER")
        else:
            parts.append("SYS: ~repeat | try:diff_tool or ANSWER")

        return " | ".join(parts)

    def _build_streak_failure_hint(self, action_type: str, tool_name: str,
                                   streak: int, tried_tools: List[str],
                                   error: str) -> str:
        """Build compressed message for consecutive failures of the same tool."""
        err_short = error[:80]
        available = self.tools.list_tools()
        untried = [t for t in available if t not in tried_tools]

        if untried:
            suggestions = ",".join(untried[:5])
            return f"OBS:FAIL {tool_name} err={err_short} | SYS: XX:{tool_name} {streak}x | ~{tool_name} | try:{suggestions}"
        else:
            tried_str = ",".join(tried_tools)
            return f"OBS:FAIL {tool_name} err={err_short} | SYS: XX:{tool_name} {streak}x | exhausted:{tried_str} | ANSWER"

    def _build_duplicate_hint(self, action_type: str, tool_name: str,
                              tried_tools: List[str]) -> str:
        """Build compressed message when the model tries the exact same call again."""
        if self.tool_memory:
            alt = self.tool_memory.suggest_alternative(action_type, tool_name)
            if alt:
                return (
                    f"SYS: DUPLICATE — you already tried this exact call. "
                    f"Do NOT repeat it. Use {alt} instead, or summarize what you have and give your ANSWER."
                )

        available = self.tools.list_tools()
        untried = [t for t in available if t not in tried_tools]
        if untried:
            suggestions = ",".join(untried[:3])
            return (
                f"SYS: DUPLICATE — you already tried this exact call. "
                f"Do NOT repeat it. Try a different tool ({suggestions}) or use the data you already have to give your ANSWER."
            )

        return (
            "SYS: DUPLICATE — you already tried this exact call. "
            "Do NOT repeat it. Summarize what you have gathered and give your ANSWER now."
        )

    def _record_session_turn(self, task: str, answer: str) -> None:
        """Record a user→assistant turn in the conversation session."""
        if not self._session:
            return
        try:
            self._session.record_turn("user", task)
            self._session.record_turn("assistant", answer)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Main run loop (non-streaming)
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Pre-call: inject factual data for queries the model tends to hallucinate
    # ------------------------------------------------------------------

    _TIME_QUERY_RE = re.compile(
        r'\b(what time|current time|what.s the time|tell me the time'
        r'|what.s the date|current date|today.s date|what day is it'
        r'|what is the date|what date is it|what day of the week)\b',
        re.IGNORECASE,
    )

    _PROCESS_QUERY_RE = re.compile(
        r'\b(top.*(process|memory|cpu|ram)|'
        r'(process|app|program)s?.*(using|consuming|taking).*(memory|cpu|ram)|'
        r'(memory|cpu|ram).*(usage|hog|hungry)|'
        r'what.*(process|app|program)s?.*(running|open|active)|'
        r'(list|show).*(process|running))\b',
        re.IGNORECASE,
    )

    _SCREEN_QUERY_RE = re.compile(
        r'\b(what.s on.*(screen|display|monitor)|'
        r'(describe|show).*(screen|display|desktop)|'
        r'what.*see on.*screen|'
        r'what.*(is|are) on my screen)\b',
        re.IGNORECASE,
    )

    _APP_INSTALLED_RE = re.compile(
        r'\b(what apps?.*(installed|have)|'
        r'(list|show).*(installed|available).*(app|program|software)|'
        r'what.*(program|software)s?.*(installed|have|on my)|'
        r'installed.*(app|program|software)s?)\b',
        re.IGNORECASE,
    )

    # Queries that need real-time / current information from the web.
    # The 3B model often answers these from stale training data instead of
    # using web_search, so we intercept and auto-search.
    #
    # This must be BROAD — even "latest Python features" needs a search
    # because the model's training data could be stale by hours.  The rule:
    # if the answer could be different today vs. yesterday, search.
    _CURRENT_INFO_RE = re.compile(
        r'\b('
        # Explicit temporal markers — ANY of these means "search"
        r'current(ly)?|right now|today|tonight|tomorrow'
        r'|this (year|month|week|season)'
        r'|in 20(2[4-9]|[3-9]\d)'
        r'|latest|recent(ly)?|newest|new(est)? (in|for|with)'
        r'|most recent|up.?to.?date|updated?s?'
        r'|what.s new|what.s changed|advances? (in|for|with|related)'
        r'|coming (soon|out|up|next)|upcoming|just (released|announced|launched)'
        # Roles / positions that change
        r'|who is the (president|prime minister|ceo|cto|king|queen|pope|mayor|governor|chancellor|leader)'
        r'|who.s the (president|prime minister|ceo|cto|king|queen|pope|mayor|governor|chancellor|leader)'
        # Stock / crypto prices
        r'|stock price|trading at|share price|market cap'
        r'|price of (bitcoin|btc|ethereum|eth|doge|crypto)'
        r'|how much is .{1,20} (stock|worth|trading)'
        r'|\b[A-Z]{1,5}\b.{0,10}(stock|price|trading|share)'
        # Weather
        r'|weather (in|for|today|tomorrow|forecast)'
        r'|what.s the weather'
        # News / events / releases
        r'|latest news|breaking news|who won|released'
        r'|score of|game score|election result'
        r'|version .{0,5} of|release notes?'
        # Forward-looking / geopolitical / analysis
        r'|what.s going to (happen|change|be)'
        r'|what will (happen|change|be|come)'
        r'|what.s expected|what.s next'
        r'|future of|outlook for|prediction.? (for|about|on)'
        r'|forecast.? (for|about|on)'
        r'|what.s ahead|going forward'
        r'|situation (in|with|regarding)'
        r'|conflict (in|with)|war (in|with|on)'
        r'|status of'
        r')\b',
        re.IGNORECASE,
    )

    # Simple factual questions — answer concisely, don't over-explain.
    _SIMPLE_FACTUAL_RE = re.compile(
        r'^(who is|what is|when is|where is|how old is|how tall is|how much)'
        r'\b.{5,80}\??$',
        re.IGNORECASE,
    )

    # Broader pattern: queries where the 3B model's knowledge is likely
    # insufficient and a web search would produce a significantly better
    # answer.  This covers research, discoveries, specific facts, medical,
    # technical details — anything beyond basic concept definitions.
    _SEARCH_BENEFICIAL_RE = re.compile(
        r'\b('
        # Research & discoveries
        r'discover(y|ies|ed)?|research (on|about|into|regarding)'
        r'|stud(y|ies) (show|about|on|suggest)'
        r'|finding(s)? (on|about|in|from)'
        r'|breakthrough(s)? (in|for|with)'
        # Medical / health / science
        r'|symptom(s)? of|side effect(s)? of|treatment for'
        r'|what causes\b|cause(s)? of .{3,30} (disease|cancer|syndrome|disorder|illness)'
        r'|benefit(s)? of|risk(s)? of|danger(s)? of'
        r'|cure for|diagnosed with'
        # Specific facts the model might get wrong
        r'|population of|gdp of|founded (in|by)'
        r'|how many .{3,30} (are there|exist|in the world)'
        r'|what happened (to|at|in|with|when)'
        r'|who (invented|created|founded|discovered|wrote|directed|designed)'
        # Technical specifics that change fast
        r'|how (do|does) .{3,30} work'
        r'|difference between .{3,30} and'
        r'|compare .{3,30} (to|vs|with|and)'
        r'|best .{3,30} (for|to|in) 20\d\d'
        r'|how to (set up|configure|install|use|fix|debug|deploy)'
        # Tell me about / explain specific things
        r'|tell me about|what (do you|is there to) know about'
        r'|explain .{3,60} (to me|in detail|briefly)'
        # Geopolitical / analysis / opinion-seeking
        r'|what (will|would|could|should|might) (happen|change)'
        r'|pros and cons of|impact of|implications of'
        r'|what.s (happening|going on) (in|with|at)'
        r'|should (i|we|you)|is it (safe|worth|good|bad)'
        r')\b',
        re.IGNORECASE,
    )

    # "Do" tasks — these should NOT trigger auto-search context.
    # They go through execution paths / tool routing instead.
    _DO_TASK_RE = re.compile(
        r'^(?:please\s+)?('
        r'open|launch|start|run|play|close|kill|stop|set|turn'
        r'|mute|unmute|install|uninstall|delete|create|write|read'
        r'|move|copy|paste|click|scroll|type|press|take|capture'
        r'|minimize|maximize|focus|snap|list windows'
        r'|search for .{3,60} and open'
        r')\b',
        re.IGNORECASE,
    )

    # "open/launch/start/run X" where X is ONLY the app name.
    # Must NOT match multi-step commands like "open Chrome and play ..."
    # or "open YouTube and search for ...".
    _OPEN_APP_RE = re.compile(
        r'^(?:please\s+)?(?:open|launch|start|run)\s+'
        r'(.+?)'
        r'\.?\s*$',
        re.IGNORECASE,
    )
    # Words that signal a multi-step intent after the app name
    _MULTI_STEP_KEYWORDS = re.compile(
        r'\b(and|then|to|,)\s+(play|search|find|go|navigate|type|open|browse|watch|download)\b',
        re.IGNORECASE,
    )

    def _pre_call_app_discovery(self) -> Optional[str]:
        """Return installed apps summary from app discovery."""
        if not self.app_discovery:
            return None
        try:
            summary = self.app_discovery.get_app_summary(max_apps=50)
            if summary:
                return summary
        except Exception:
            pass
        return None

    # ------------------------------------------------------------------
    # Complexity estimation — hybrid UX
    # ------------------------------------------------------------------

    _BACKGROUND_RE = re.compile(
        r'\b(?:research|analyze|compare|build|create|monitor)\b.*'
        r'\b(?:report|document|analysis|spreadsheet|presentation)\b|'
        r'\b(?:book|reserve|purchase|order|register)\b|'
        r'\b(?:monitor|track|watch)\b.*\b(?:price|stock|change|update)\b',
        re.IGNORECASE,
    )

    def _estimate_complexity(self, task: str) -> str:
        """Classify a task as 'inline' or 'background'.

        Background tasks are complex, multi-step workflows that should
        be auto-promoted to the BackgroundTaskManager so the user gets
        an immediate response with a task ID.
        """
        if self._BACKGROUND_RE.search(task):
            return "background"
        return "inline"

    # Product identity queries — must be answered from skill content,
    # NEVER from the base model (which would respond as "Phi/Microsoft").
    _PRODUCT_INFO_RE = re.compile(
        r'\b(?:what are you|who (?:are|made|created|built|developed) you'
        r'|what can you do|what is (?:sovereign\s*titan|titan|this (?:system|ai|tool))'
        r'|tell me about (?:yourself|titan|sovereign)'
        r'|who is (?:meredosia|your (?:creator|developer|maker))'
        r'|what (?:tools|features|capabilities|models) do you (?:have|use|support)'
        r'|how (?:do(?:es)? (?:titan|this|you|sovereign) work)'
        r'|what company|hardware requirements|supported platforms'
        r'|how.+get started'
        r'|sovereign titan|meredosia sovereign)\b',
        re.IGNORECASE,
    )

    def _try_product_info(self, task: str) -> Optional[Dict[str, Any]]:
        """Fast-path for product identity queries.

        Catches "what are you?", "who made you?", "what can you do?" etc.
        and answers from the product-self-knowledge skill file instead of
        letting the base model respond with its factory identity.
        """
        if not self._PRODUCT_INFO_RE.search(task):
            return None

        # Get skill content from SkillRegistry
        skill_registry = getattr(self, '_skill_registry', None)
        if not skill_registry:
            return None

        skill_content = skill_registry.get_content("product-self-knowledge")
        if not skill_content:
            return None

        # Use the model to generate a natural answer FROM the skill content
        if not self.model:
            return None

        prompt = (
            f"User question: {task}\n\n"
            f"Answer using ONLY the following product information. "
            f"Be conversational and helpful. Do NOT introduce yourself as "
            f"any other AI. You ARE Sovereign Titan.\n\n"
            f"{skill_content[:4000]}\n\n"
            f"Answer:"
        )
        try:
            answer = self.model.generate(
                prompt=prompt,
                system=(
                    "You are Sovereign Titan, an autonomous AI operating system "
                    "created by Meredosia Sovereign. Answer product questions "
                    "using the provided facts. NEVER say you are Phi, GPT, "
                    "Claude, Gemini, or any other AI. You are Sovereign Titan."
                ),
                temperature=0.3,
                max_tokens=500,
                priority="chat",
            )
            if answer:
                answer = self._sanitize_answer(answer).strip()
                if answer:
                    self.logger.info("Product info fast-path for: %s", task[:60])
                    return {
                        "answer": answer,
                        "reasoning_trace": [],
                        "tools_used": [],
                        "iterations": 0,
                        "route": "product_info",
                    }
        except Exception as exc:
            self.logger.debug("Product info generation failed: %s", exc)

        return None

    def _try_fast_launch(self, task: str) -> Optional[Dict[str, Any]]:
        """Fast-path for 'open/launch X' when X is an installed app.

        Bypasses the model entirely — if the app is found in AppDiscovery,
        execute system_control(start_program) directly and return the result.
        Returns None if not applicable (query is not a simple app launch,
        the app is not installed, or the query is multi-step).
        """
        if not self.app_discovery:
            return None

        match = self._OPEN_APP_RE.match(task.strip())
        if not match:
            return None

        app_name = match.group(1).strip()

        # Strip articles and filler: "the xbox app" → "xbox"
        app_name = re.sub(r'^(?:the|a|an)\s+', '', app_name, flags=re.IGNORECASE)
        app_name = re.sub(r'\s+(?:app|application|program)$', '', app_name, flags=re.IGNORECASE)
        app_name = app_name.strip()

        if not app_name:
            return None

        # Reject multi-step commands like "open Chrome and play ..."
        if self._MULTI_STEP_KEYWORDS.search(app_name):
            self.logger.debug(
                "Fast-launch skipped (multi-step intent): %s", task[:80],
            )
            return None

        # Check if the app resolves to an installed executable
        try:
            resolved = self.app_discovery.resolve(app_name)
        except Exception:
            resolved = None

        if not resolved:
            return None

        self.logger.info(
            "Fast-path app launch: '%s' -> %s", app_name, resolved,
        )

        # Execute system_control directly — pass the pre-resolved URI/path
        # so system_control doesn't re-resolve (which would double the work
        # and could yield a different result).
        tool_input = {"action": "start_program", "target": resolved}
        try:
            result = self.tools.execute("system_control", **tool_input)
        except Exception as exc:
            self.logger.warning("Fast-path launch failed: %s", exc)
            return None

        if result.success:
            answer = f"Launched {app_name}."
            # Run visual verification if available
            enhanced = self._visual_verify_start_program(
                result, "system_control", tool_input,
            )
            if enhanced != str(result):
                answer = f"Launched {app_name}. {enhanced}"
        else:
            answer = f"Failed to launch {app_name}: {result.error}"

        return {
            "answer": answer,
            "reasoning_trace": [{
                "thought": f"User wants to open {app_name}, which is installed.",
                "action": "system_control",
                "action_input": tool_input,
                "observation": str(result.output if result.success else result.error),
            }],
            "tools_used": [{"tool": "system_control", "input": tool_input}],
            "iterations": 1,
        }

    def _pre_call_screen(self) -> Optional[str]:
        """Call screen_interact(look) and return screen description."""
        screen_tool = self.tools.get("screen_interact")
        if not screen_tool:
            return None
        try:
            result = screen_tool.execute(action="look")
            if result.success and result.output:
                return str(result.output)
        except Exception:
            pass
        return None

    def _pre_call_clock(self) -> Optional[str]:
        """Call the clock tool and return a context string with current time."""
        clock_tool = self.tools.get("clock")
        if not clock_tool:
            return None
        try:
            result = clock_tool()
            if result.success and isinstance(result.output, dict):
                d = result.output
                return (
                    f"Current time: {d.get('time', '?')}, "
                    f"Date: {d.get('date', '?')}, "
                    f"Timezone: {d.get('timezone', '?')}, "
                    f"UTC: {d.get('utc', '?')}."
                )
        except Exception:
            pass
        return None

    def _pre_call_processes(self) -> Optional[str]:
        """Call system_map(processes) and return a context string."""
        sysmap_tool = self.tools.get("system_map")
        if not sysmap_tool:
            return None
        try:
            result = sysmap_tool(query_type="processes")
            if result.success:
                text = str(result.output)
                if len(text) > 1500:
                    text = text[:1500] + "..."
                return (
                    f"Running processes:\n{text}"
                )
        except Exception:
            pass
        return None

    # ------------------------------------------------------------------
    # Clarification forcing
    # ------------------------------------------------------------------

    # Bare verb patterns: verb + optional whitespace, no meaningful object
    _BARE_VERB_RE = re.compile(
        r'^(?:please\s+)?'
        r'(open|search|play|find|run|launch|start|close|kill|delete|install|download)\s*'
        r'[.!?]?\s*$',
        re.IGNORECASE,
    )

    # Ambiguous pronoun references
    _AMBIGUOUS_PRONOUN_RE = re.compile(
        r'^(?:please\s+)?'
        r'(do|run|open|play|search|close|delete|fix|change|update|set|move)\s+'
        r'(it|that|this|them|those|the thing|the one)\s*[.!?]?\s*$',
        re.IGNORECASE,
    )

    _CLARIFICATION_TEMPLATES = {
        "open": "What would you like me to open?",
        "search": "What would you like me to search for?",
        "play": "What would you like me to play?",
        "find": "What would you like me to find?",
        "run": "What would you like me to run?",
        "launch": "What would you like me to launch?",
        "start": "What would you like me to start?",
        "close": "What would you like me to close?",
        "kill": "What process would you like me to kill?",
        "delete": "What would you like me to delete?",
        "install": "What would you like me to install?",
        "download": "What would you like me to download?",
    }

    def _needs_clarification(self, task: str) -> Optional[str]:
        """Check if the task is too vague and needs clarification.

        Returns a clarification question string, or None if the task is clear.
        """
        stripped = task.strip()

        # Check bare verbs with no object
        bare_match = self._BARE_VERB_RE.match(stripped)
        if bare_match:
            verb = bare_match.group(1).lower()
            return self._CLARIFICATION_TEMPLATES.get(
                verb, f"Could you be more specific about what you'd like me to {verb}?"
            )

        # Check ambiguous pronoun references
        pronoun_match = self._AMBIGUOUS_PRONOUN_RE.match(stripped)
        if pronoun_match:
            verb = pronoun_match.group(1).lower()
            pronoun = pronoun_match.group(2).lower()
            return f"What does '{pronoun}' refer to? Could you specify what you'd like me to {verb}?"

        return None

    # ------------------------------------------------------------------
    # Search result synthesis
    # ------------------------------------------------------------------

    _SYNTHESIS_SYSTEM = (
        "You are answering a question using ONLY the search results provided. "
        "RULES:\n"
        "- State ONLY facts that appear in the search results.\n"
        "- Do NOT add information from your own knowledge.\n"
        "- Do NOT mix up people, dates, or events.\n"
        "- Do NOT speculate or hedge — if the results answer the question, state the answer.\n"
        "- Do NOT include URLs or source references.\n"
        "- Do NOT say 'according to search results' — just state the facts.\n"
        "- Keep it short."
    )

    def _synthesize_search_answer(
        self, question: str, search_text: str, concise: bool = False,
    ) -> Optional[str]:
        """Synthesize a natural answer from raw search results.

        Uses a strict prompt that prevents the model from hallucinating
        by requiring it to only state facts present in the search text.
        """
        if concise:
            instruction = "Answer in ONE sentence using ONLY facts from the search results."
        else:
            instruction = (
                "Give a comprehensive, well-structured answer using ONLY facts from "
                "the search results. Use ## markdown headers for major sections, "
                "bullet points (- ) for key details, and **bold** for important "
                "names, dates, and numbers. Be specific and factual, not vague."
            )

        prompt = (
            f"{instruction}\n\n"
            f"Question: {question}\n\n"
            f"Search results:\n{search_text[:2000]}\n\n"
            f"Answer:"
        )
        try:
            raw = self.model.generate(
                prompt=prompt,
                system=self._SYNTHESIS_SYSTEM,
                temperature=0.05,
                max_tokens=150 if concise else 600,
                priority="chat",
            )
            answer = self._sanitize_answer(raw).strip()
            return answer if answer else None
        except Exception:
            return None

    # ------------------------------------------------------------------
    # MCTS Sandbox (sequential code verification)
    # ------------------------------------------------------------------

    _MCTS_TRIGGER_RE = re.compile(
        r'\b(?:solve|compute|calculate|find|evaluate|verify|prove|check|'
        r'what\s+is|how\s+many|determine)\b.*'
        r'\b(?:code|program|script|algorithm|function|formula|equation|'
        r'math|prime|factorial|fibonacci|sort|sum|product|result)\b',
        re.IGNORECASE,
    )

    def _try_mcts_verification(self, task: str) -> Optional[Dict[str, Any]]:
        """Try MCTS sandbox verification for code/math problems.

        Returns a full result dict if MCTS was used and produced a winner,
        or None to fall through to the normal ReAct loop.
        """
        from sovereign_titan import settings

        if not settings.TITAN_MCTS_ENABLED or self._mcts_engine is None:
            return None

        if not self._MCTS_TRIGGER_RE.search(task):
            return None

        self.logger.info("MCTS sandbox triggered for: %s", task[:80])

        try:
            result = self._mcts_engine.evaluate(
                problem=task,
                num_paths=settings.TITAN_MCTS_NUM_PATHS,
            )

            if result.winning_path:
                answer_parts = []
                if result.winning_path.reasoning:
                    answer_parts.append(result.winning_path.reasoning)
                if result.winning_path.stdout:
                    answer_parts.append(f"Result: {result.winning_path.stdout}")
                answer_parts.append(
                    f"\n[Verified via MCTS: {result.paths_succeeded}/{result.paths_evaluated} "
                    f"paths succeeded, winner=Path {result.winning_path.id}]"
                )

                return {
                    "answer": "\n\n".join(answer_parts),
                    "reasoning_trace": [
                        {
                            "type": "mcts",
                            "paths_evaluated": result.paths_evaluated,
                            "paths_succeeded": result.paths_succeeded,
                            "winner": result.winning_path.id,
                            "total_time": result.total_time,
                        }
                    ],
                    "tools_used": ["mcts_sandbox"],
                    "iterations": 1,
                }
            else:
                self.logger.info("MCTS: No winning path, falling through to ReAct")
                return None

        except Exception as exc:
            self.logger.warning("MCTS evaluation failed: %s", exc)
            return None

    # ------------------------------------------------------------------
    # Execution path routing
    # ------------------------------------------------------------------

    def _try_execution_path(self, task: str) -> Optional[Dict[str, Any]]:
        """Try to match and execute a deterministic execution path.

        Returns a full result dict if a path matched and executed,
        or None to fall through to the normal ReAct loop.
        """
        if not self.execution_path_router:
            return None

        match = self.execution_path_router.match(task)
        if not match:
            return None

        path, params = match

        # Semantic veto: if the classifier says "research" or "analysis" and
        # the matched path is NOT a research-oriented path, skip it so the
        # request falls through to DAG / ReAct where web_search can run.
        _RESEARCH_PATHS = frozenset({"research_and_report", "search_only"})
        if path.name not in _RESEARCH_PATHS and self._semantic_classifier:
            try:
                sem_type = self._semantic_classifier.classify(task)
                if sem_type in ("research", "analysis"):
                    self.logger.info(
                        "Semantic veto: '%s' classified as %s — skipping path '%s'",
                        task[:60], sem_type, path.name,
                    )
                    return None
            except Exception:
                pass  # classifier unavailable — proceed normally

        self.logger.info(
            "Execution path '%s' matched for: %s", path.name, task[:80],
        )
        result = self.execution_path_router.execute(
            path, params, task,
            visual_verify_fn=self._visual_verify_start_program,
        )

        # For search_only results, pass through the model for synthesis
        # instead of returning raw search snippets.
        if path.name == "search_only" and result and result.get("answer"):
            raw_answer = result["answer"]
            # Detect if this is raw search results (numbered list format)
            if raw_answer and (raw_answer.startswith("1.") or "\n1." in raw_answer[:50]):
                try:
                    is_simple = self._SIMPLE_FACTUAL_RE.search(task) is not None
                    synthesized = self._synthesize_search_answer(
                        task, raw_answer, concise=is_simple,
                    )
                    if synthesized:
                        result["answer"] = synthesized
                except Exception as exc:
                    self.logger.debug("Search synthesis failed: %s", exc)

        return result

    # Regex to detect external AI delegation requests
    _EXTERNAL_AI_RE = re.compile(
        r'\b(?:ask|use|query|call|consult|have|let|get)\s+'
        r'(?P<provider>gemini|claude(?!\s*code\b)(?!\s*cli\b)|chatgpt|gpt|openai)\s+'
        r'(?:to\s+)?(?P<prompt>.+)',
        re.IGNORECASE,
    )

    def _try_external_ai(self, task: str) -> Optional[Dict[str, Any]]:
        """Fast-path for 'ask gemini/claude/chatgpt ...' queries.

        Routes directly to the external_ai tool without going through
        the 3B model, which would otherwise ignore the provider request
        and use the calculator or web_search instead.
        """
        m = self._EXTERNAL_AI_RE.search(task)
        if not m:
            return None

        if not self.tools:
            return None

        tool_names = self.tools.list_tools() if hasattr(self.tools, 'list_tools') else []
        if "external_ai" not in tool_names:
            return None

        raw_provider = m.group("provider").lower()
        # Normalize provider names
        provider_map = {
            "gemini": "gemini",
            "claude": "claude",
            "chatgpt": "chatgpt",
            "gpt": "chatgpt",
            "openai": "chatgpt",
        }
        provider = provider_map.get(raw_provider, raw_provider)
        prompt = m.group("prompt").strip()

        result = self.tools.execute("external_ai", provider=provider, prompt=prompt)

        answer = str(result.output) if result.success else str(result.error)

        return {
            "answer": answer,
            "reasoning_trace": [{
                "thought": f"User asked to delegate to {provider}",
                "action": "external_ai",
                "action_input": {"provider": provider, "prompt": prompt},
                "observation": answer,
            }],
            "tools_used": [{"tool": "external_ai", "input": {"provider": provider, "prompt": prompt}}],
            "iterations": 1,
        }

    # Regex to detect memory recall queries
    _MEMORY_RECALL_RE = re.compile(
        r'\b(?:what|do you)\b.+\b(?:we|were|was)\b.+\b(?:talking|discussing|said|chatting)\b|'
        r'\b(?:remember|recall|remind)\b.+\b(?:earlier|before|yesterday|last\s+time|previous)\b|'
        r'\b(?:what did I|what was I|what were we)\b.+\b(?:ask|say|tell|discuss)\b|'
        r'\b(?:our|my)\s+(?:previous|earlier|last)\s+(?:conversation|chat|discussion)\b',
        re.IGNORECASE,
    )

    def _try_memory_recall(self, task: str) -> Optional[Dict[str, Any]]:
        """Auto-fire memory_search for memory recall queries.

        When the user asks "what were we talking about earlier?" or similar,
        bypass the ReAct loop and directly invoke the memory_search tool,
        then synthesize a friendly answer from the results.
        """
        # Check via semantic classifier first, then regex fallback
        is_recall = False
        if self._semantic_classifier:
            try:
                cat = self._semantic_classifier.classify(task)
                if cat == "memory_recall":
                    is_recall = True
            except Exception:
                pass

        if not is_recall:
            is_recall = bool(self._MEMORY_RECALL_RE.search(task))

        if not is_recall:
            return None

        # Check that memory_search tool is available
        if not self.tools:
            return None
        tool_names = self.tools.list_tools() if hasattr(self.tools, 'list_tools') else []
        if "memory_search" not in tool_names:
            return None

        self.logger.info("Auto-triggering memory_search for recall query")
        result = self.tools.execute("memory_search", query=task, n_results=5)

        if not result.success or not result.output:
            return {
                "answer": "I don't have any relevant memories from our previous conversations.",
                "reasoning_trace": [],
                "tools_used": [{"tool": "memory_search", "input": {"query": task}}],
                "iterations": 1,
            }

        # Synthesize a friendly answer from memory results
        memories = result.output
        if isinstance(memories, list):
            memory_text = "\n".join(
                f"- {m.get('text', str(m))[:200]}"
                for m in memories[:5]
            )
        else:
            memory_text = str(memories)[:800]

        # Use the model to produce a conversational summary if available
        answer = memory_text
        if self.model:
            try:
                synth_prompt = (
                    f"The user asked: {task}\n\n"
                    f"Here are relevant past conversation memories:\n{memory_text}\n\n"
                    "Summarize what was discussed in 2-3 sentences, speaking naturally."
                )
                answer = self.model.generate(
                    prompt=synth_prompt,
                    temperature=0.7,
                    max_tokens=256,
                    priority="chat",
                )
            except Exception:
                pass

        return {
            "answer": answer,
            "reasoning_trace": [{
                "thought": "User is asking about past conversations",
                "action": "memory_search",
                "action_input": {"query": task},
                "observation": memory_text[:500],
            }],
            "tools_used": [{"tool": "memory_search", "input": {"query": task}}],
            "iterations": 1,
        }

    def _pre_search_current_info(self, task: str) -> Optional[str]:
        """Auto-search for queries that need real-time information.

        The 3B model often answers from stale training data for questions
        about current events, stock prices, weather, etc.  This detects
        those patterns and does a web search automatically, then formats
        a concise answer from the results.
        """
        if not self._CURRENT_INFO_RE.search(task):
            # Also catch implicit present-tense "who is the president" etc.
            # even without an explicit temporal marker.
            if not re.search(
                r'^who is the (president|prime minister|ceo|pope|king|queen)',
                task, re.IGNORECASE,
            ):
                return None

        search_tool = self.tools.get("web_search")
        if not search_tool:
            return None

        # Build a focused search query from the user's question
        query = task.strip().rstrip('?.')
        # Add temporal context to help search engines return current results
        from datetime import datetime
        year = datetime.now().year
        month = datetime.now().strftime("%B")
        query = f"{query} {month} {year}"

        try:
            result = search_tool.execute(query=query, max_results=3)
            if not result.success or not result.output:
                return None

            search_text = str(result.output)

            # For simple factual questions, extract a concise answer
            # using the reasoning model to summarize search results.
            is_simple = self._SIMPLE_FACTUAL_RE.search(task) is not None

            if is_simple:
                try:
                    answer = self._synthesize_search_answer(
                        task, search_text, concise=True,
                    )
                    if answer:
                        return answer
                except Exception:
                    pass

            # For complex current-info queries, synthesize a structured answer
            # so the ReAct loop can synthesize from real data.
            answer = self._synthesize_search_answer(task, search_text, concise=False)
            if answer:
                return answer
            return None

        except Exception as exc:
            self.logger.debug("Pre-search current info failed: %s", exc)
            return None

    # Queries that are clearly NOT search-worthy: greetings, commands, etc.
    _NO_SEARCH_RE = re.compile(
        r'^(?:please\s+)?('
        r'hi\b|hello\b|hey\b|thanks\b|thank you|good (morning|afternoon|evening|night)'
        r'|open\b|launch\b|start\b|run\b|play\b|close\b|kill\b|stop\b'
        r'|set\b|turn\b|mute\b|unmute\b|install\b|uninstall\b|delete\b'
        r'|create\b|write\b|read\b|move\b|copy\b|paste\b|click\b'
        r'|scroll\b|type\b|press\b|take\b|capture\b|minimize\b|maximize\b'
        r'|snap\b|focus\b|list windows'
        r'|what time|what.s the time|current time|what.s the date'
        r'|what.s on.*(screen|display)|describe.*(screen|desktop)'
        r'|top.*(process|memory|cpu)|what.*(process|app).*(running|open)'
        r'|what apps?.*(installed|have)'
        r'|who are you|what are you|what.s your name'
        r'|what do you think|do you believe|you believe'
        r'|what is your opinion|what are your thoughts'
        r')',
        re.IGNORECASE,
    )

    def _auto_search_context(self, task: str) -> Optional[str]:
        """Auto-search for ANY informational query and inject results as context.

        The local model's training data is limited and often stale.  Rather
        than trying to enumerate every possible "search-worthy" query with
        narrow regexes, we now DEFAULT to searching for any query that isn't
        a command/action.  This ensures the model always has real data to
        work with instead of hallucinating or refusing.

        Returns a context string or None.
        """
        # Skip obvious non-search tasks (greetings, commands, system queries)
        if self._NO_SEARCH_RE.search(task):
            return None

        # Skip task types that don't benefit from web search (math, app launch, etc.)
        _no_search_types = {"calculate", "open_url", "open_program", "screenshot",
                            "audio_control", "power_control", "file_read",
                            "file_write", "file_delete", "kill_process",
                            "play_media"}
        if self._classify_task(task) in _no_search_types:
            return None

        # Already handled by _pre_search_current_info (tier 1 fast-path)
        if self._CURRENT_INFO_RE.search(task):
            return None
        if re.search(
            r'^who is the (president|prime minister|ceo|pope|king|queen)',
            task, re.IGNORECASE,
        ):
            return None

        # Very short queries (< 3 words) are likely commands, not searches
        if len(task.split()) < 3:
            return None

        search_tool = self.tools.get("web_search")
        if not search_tool:
            return None

        self.logger.info("Auto-search context for: %s", task[:60])

        # Build search query from the user's question
        query = task.strip().rstrip('?.')

        try:
            result = search_tool.execute(query=query, max_results=5)
            if not result.success or not result.output:
                return None

            search_text = str(result.output)
            if len(search_text) > 2000:
                search_text = search_text[:2000]

            return (
                f"[WEB SEARCH RESULTS — use these to answer the user's query. "
                f"You HAVE internet access through your web_search tool. "
                f"Synthesize a helpful answer from these results.]\n"
                f"{search_text}"
            )

        except Exception as exc:
            self.logger.debug("Auto-search context failed: %s", exc)
            return None

    _FILE_SEARCH_RE = re.compile(
        r'^(?:please\s+)?(?:open|launch|start|run|find|search for|where is)'
        r'\s+(?:the\s+)?(?:file\s+)?(?:folder\s+)?(?:directory\s+)?(?:document\s+)?(?:app\s+)?(.+?)\.?\s*$',
        re.IGNORECASE,
    )

    def _auto_file_search_context(self, task: str) -> Optional[str]:
        """Auto-scan local filesystem when the user asks to open/find a file or app.

        Acts as a fallback when AppDiscovery fast-path fails to resolve.
        Returns a context string with matching file paths, or None.
        """
        m = self._FILE_SEARCH_RE.match(task)
        if not m:
            return None

        target = m.group(1).strip()

        # Strip trailing conversational noise
        noise_phrases = [
            " found on the desktop", " on the desktop", " on my desktop",
            " in documents", " on my computer", " in my downloads",
        ]
        target_lower = target.lower()
        for noise in noise_phrases:
            if target_lower.endswith(noise):
                target = target[:-len(noise)].strip()
                break

        # Skip URLs and multi-step commands
        if re.search(r'https?://', target) or ' and ' in target.lower():
            return None

        if "file_search" not in self.tools.tools:
            return None

        try:
            result = self.tools.execute("file_search", query=target)
            if not result.success or not result.output:
                return None

            return (
                f"[LOCAL FILE SEARCH RESULTS — The system automatically scanned "
                f"the drive for '{target}'. Use the absolute paths below if you "
                f"need to open, read, or execute it:]\n{result.output}"
            )
        except Exception as exc:
            self.logger.debug("Auto-file-search failed: %s", exc)
            return None

    def _try_fast_answer(self, task: str) -> Optional[str]:
        """Bypass the ReAct loop for simple factual queries.

        Small models ignore pre-injected context and call tools anyway,
        wasting iterations.  For queries with deterministic answers we
        call the tool directly and return a formatted answer.
        """
        result = self._try_fast_answer_detailed(task)
        if result:
            return result["answer"]
        return None

    def _try_fast_answer_detailed(self, task: str) -> Optional[Dict[str, str]]:
        """Like _try_fast_answer but returns tool/thought metadata for streaming.

        Returns dict with keys: answer, thought, tool, tool_input
        """
        # Time queries
        if self._TIME_QUERY_RE.search(task):
            ctx = self._pre_call_clock()
            if ctx:
                return {
                    "answer": ctx,
                    "thought": "The user is asking about the current time. Let me check the clock.",
                    "tool": "clock",
                    "tool_input": "get_time",
                }

        # Screen description queries
        if self._SCREEN_QUERY_RE.search(task):
            ctx = self._pre_call_screen()
            if ctx:
                return {
                    "answer": ctx,
                    "thought": "The user wants to know what's on the screen. Let me take a look.",
                    "tool": "screen_interact",
                    "tool_input": "look",
                }

        # Process / memory queries
        if self._PROCESS_QUERY_RE.search(task):
            ctx = self._pre_call_processes()
            if ctx:
                return {
                    "answer": ctx,
                    "thought": "The user is asking about running processes. Let me check the system.",
                    "tool": "system_map",
                    "tool_input": "processes",
                }

        # Installed apps queries
        if self._APP_INSTALLED_RE.search(task):
            ctx = self._pre_call_app_discovery()
            if ctx:
                return {
                    "answer": ctx,
                    "thought": "The user wants to know about installed applications. Let me check.",
                    "tool": "app_discovery",
                    "tool_input": "list",
                }

        # Current info queries (president, stocks, weather, news)
        current = self._pre_search_current_info(task)
        if current:
            return {
                "answer": current,
                "thought": f"This question needs up-to-date information. Let me search the web for the latest data.",
                "tool": "web_search",
                "tool_input": task.strip().rstrip('?.'),
            }

        return None

    def run(self, task: str, context: Optional[str] = None) -> Dict[str, Any]:
        """
        Run the ReAct loop to complete a task.

        Args:
            task: The user's task/question
            context: Optional additional context

        Returns:
            Dictionary with 'answer', 'reasoning_trace', and 'tools_used'
        """
        # Fast path: product identity queries ("what are you?", "who made you?")
        # Must run FIRST to prevent the base model from identifying as Phi/Microsoft.
        product_info = self._try_product_info(task)
        if product_info:
            self._record_session_turn(task, product_info.get("answer", ""))
            return product_info

        # Fast path: direct app launch (bypasses model completely)
        fast_launch = self._try_fast_launch(task)
        if fast_launch:
            self.logger.info("Fast-path app launch for: %s", task[:60])
            self._record_session_turn(task, fast_launch.get("answer", ""))
            return fast_launch

        # Fast path: execution path router (deterministic multi-step workflows)
        path_result = self._try_execution_path(task)
        if path_result:
            self.logger.info("Execution path for: %s", task[:60])
            self._record_session_turn(task, path_result.get("answer", ""))
            return path_result

        # Auto-promote complex tasks to background
        bg_manager = getattr(self, 'bg_manager', None)
        if bg_manager and self._estimate_complexity(task) == "background":
            try:
                task_id = bg_manager.submit(task)
                self.logger.info("Auto-promoted to background task %s: %s", task_id, task[:60])
                self._record_session_turn(task, f"Background task {task_id} started.")
                return {
                    "answer": f"This is a complex task — I've started it in the background. Task ID: {task_id}",
                    "reasoning_trace": [],
                    "tools_used": [],
                    "iterations": 0,
                    "background_task_id": task_id,
                }
            except Exception as exc:
                self.logger.debug("Background promotion failed, falling through: %s", exc)

        # DAG task execution (Phase 5) — try before model loop
        if self._task_planner and self._dag_executor:
            try:
                from sovereign_titan.agents.task_planner import is_complex_task
                if is_complex_task(task):
                    dag_result = self._try_dag_execution(task, context)
                    if dag_result:
                        self.logger.info("DAG execution for: %s", task[:60])
                        self._record_session_turn(task, dag_result.get("answer", ""))
                        return dag_result
            except Exception as exc:
                self.logger.debug("DAG check failed: %s", exc)

        # MCTS sandbox: sequential code verification for math/code problems
        mcts_result = self._try_mcts_verification(task)
        if mcts_result:
            self.logger.info("MCTS verification for: %s", task[:60])
            self._record_session_turn(task, mcts_result.get("answer", ""))
            return mcts_result

        # Fast path: external AI delegation ("ask gemini ...", "use claude ...")
        ext_result = self._try_external_ai(task)
        if ext_result:
            self.logger.info("Fast-path external AI for: %s", task[:60])
            self._record_session_turn(task, ext_result.get("answer", ""))
            return ext_result

        # Fast path: memory recall — auto-fire memory_search for "what
        # were we talking about" type queries.
        recall_result = self._try_memory_recall(task)
        if recall_result:
            self.logger.info("Memory recall for: %s", task[:60])
            self._record_session_turn(task, recall_result.get("answer", ""))
            return recall_result

        # Clarification check: reject vague commands
        clarification = self._needs_clarification(task)
        if clarification:
            self.logger.info("Clarification needed for: %s", task[:60])
            self._record_session_turn(task, clarification)
            return {
                "answer": clarification,
                "reasoning_trace": [],
                "tools_used": [],
                "iterations": 0,
                "clarification": True,
            }

        # Fast path: deterministic answers without model involvement
        fast = self._try_fast_answer(task)
        if fast:
            self.logger.info("Fast-path answer for: %s", task[:60])
            self._record_session_turn(task, fast)
            return {
                "answer": fast,
                "reasoning_trace": [],
                "tools_used": [],
                "iterations": 0,
            }

        system_prompt, dynamic_ctx = self._build_system_prompt(query=task)
        action_type = self._classify_task(task)

        # Start prediction capture for this interaction
        _interaction_id = f"run_{id(task)}_{int(time.time())}"
        if self._prediction_capture:
            self._prediction_capture.start_interaction(
                _interaction_id, task,
                system_prompt_hash=str(hash(system_prompt[:200])),
            )

        messages = []

        # Dynamic context (time, tool hints, cognitive state) goes in the user
        # message so the static system prefix matches the KV cache warmup.
        if dynamic_ctx:
            messages.append(f"[Dynamic Context]\n{dynamic_ctx}")

        # Inject conversation history from session (multi-turn memory)
        if self._session:
            try:
                conv_ctx = self._session.get_augmented_context(task)
                if conv_ctx:
                    messages.append(conv_ctx)
            except Exception as exc:
                self.logger.debug("Session context failed: %s", exc)

        if context:
            messages.append(f"Context: {context}\n")

        # Auto-search: inject web results for knowledge-gap queries
        search_ctx = self._auto_search_context(task)
        if search_ctx:
            messages.append(search_ctx)

        # Auto-file-search: inject local file paths for unmapped applications/documents
        file_search_ctx = self._auto_file_search_context(task)
        if file_search_ctx:
            messages.append(file_search_ctx)

        # Prepend HUD header to task
        hud = self._build_hud_header()
        if hud:
            messages.append(f"{hud}\nTask: {task}")
        else:
            messages.append(f"Task: {task}")

        # Lightweight planning for multi-step tasks
        # Use consolidated mode: plan + first action in a single GPU pass
        plan = self._generate_plan(task, system_prompt, context, consolidated=True)
        consolidated_first_action = None
        if plan:
            # Check if the consolidated plan contains an ACTION (first step)
            if re.search(r'ACTION:\s*\w', plan):
                # Extract the plan line and the first action separately
                plan_line_match = re.match(r'(PLAN:.*?)(?=\nTHOUGHT:|\nACTION:)', plan, re.DOTALL)
                if plan_line_match:
                    messages.append(plan_line_match.group(1).strip())
                    # The remainder is the first action — will be parsed as iteration 0
                    consolidated_first_action = plan[plan_line_match.end():].strip()
                else:
                    messages.append(plan)
            else:
                messages.append(plan)

        reasoning_trace = []
        tools_used = []
        tried_tools: List[str] = []  # All tools attempted this session
        _tool_failure_counts: Dict[str, int] = {}
        _blocked_tools: set = set()
        format_failures = 0
        tool_fail_streak = 0
        unknown_tool_streak = 0
        refusal_intercepted = False
        quality_retried = False
        last_failed_tool: Optional[str] = None
        last_action_sig: Optional[str] = None
        last_dupe_sig: Optional[str] = None
        consecutive_dupes = 0

        # Adaptive temperature based on query type
        react_temperature = self._classify_temperature(task)

        for iteration in range(self.max_iterations):
            messages = self._compress_context(messages, iteration)

            # --- Pipeline consolidation: use pre-generated first action ---
            if iteration == 0 and consolidated_first_action:
                response = consolidated_first_action
                consolidated_first_action = None  # Consumed
                self.logger.debug("Using consolidated plan+action (saved 1 GPU round-trip)")
            else:
                full_prompt = "\n\n".join(messages)
                response = self.model.generate(
                    prompt=full_prompt,
                    system=system_prompt,
                    temperature=react_temperature,
                    max_tokens=self.max_tokens,
                    stop_sequences=self.STOP_SEQUENCES,
                    priority="chat",
                )

            parsed = self._parse_response(response)
            reasoning_trace.append(parsed)

            # Detailed logging for diagnosing tool selection issues
            self.logger.info(
                "ReAct iter %d: type=%s action=%s | raw=%s",
                iteration + 1,
                parsed['type'],
                parsed.get('action', '-'),
                response[:200].replace('\n', ' '),
            )

            if parsed['type'] == 'answer':
                # If a multi-step plan exists and we haven't completed all
                # steps, reject the premature ANSWER and re-prompt (once).
                has_plan = bool(plan and "\n" in plan)
                plan_steps = len(re.findall(r'^\d+\.', plan, re.MULTILINE)) if plan else 0
                steps_done = len(tools_used)
                if has_plan and steps_done < plan_steps and steps_done > 0:
                    self.logger.info(
                        "Model tried to ANSWER mid-plan (step %d/%d); "
                        "re-prompting to continue.", steps_done, plan_steps,
                    )
                    messages.append(
                        f"You completed step {steps_done} of {plan_steps} but "
                        f"tried to answer early. The user asked you to ALSO do "
                        f"the remaining steps. Continue with THOUGHT then "
                        f"ACTION/ACTION_INPUT for the next step."
                    )
                    # Only reject once — set plan to None so next ANSWER is accepted
                    plan = None
                    continue

                # Refusal interceptor: catch alignment bleed in answer
                answer_text = parsed['content']
                if (not refusal_intercepted
                        and self._REFUSAL_RE.search(answer_text)
                        and iteration < self.max_iterations - 1):
                    self.logger.warning(
                        "Refusal intercepted at iteration %d: %s",
                        iteration, answer_text[:100],
                    )
                    messages.append(
                        "SYSTEM OVERRIDE: Your response contained a false claim about "
                        "your capabilities. You ARE Sovereign Titan with full web_search "
                        "access. Do NOT claim you cannot browse the web. "
                        "Use the web_search tool NOW to answer the user's question."
                    )
                    refusal_intercepted = True
                    continue

                # Quality gate: retry once if answer is too short/repetitive/filler-heavy
                sanitized = self._sanitize_answer(parsed['content'])
                if not quality_retried and iteration < self.max_iterations - 1:
                    quality_hint = self._check_answer_quality(sanitized, task)
                    if quality_hint:
                        self.logger.info(
                            "Quality gate triggered: %s", quality_hint[:80],
                        )
                        messages.append(
                            f"QUALITY CHECK FAILED: {quality_hint} "
                            f"Rewrite your ANSWER with improved quality."
                        )
                        quality_retried = True
                        continue

                self._end_capture(_interaction_id, sanitized, True)
                return {
                    "answer": sanitized,
                    "reasoning_trace": reasoning_trace,
                    "tools_used": tools_used,
                    "iterations": iteration + 1
                }

            elif parsed['type'] == 'action':
                format_failures = 0

                # --- Multi-action parallel path ---
                multi_actions = self._parse_multi_actions(response)
                if len(multi_actions) > 1:
                    self.logger.info(
                        "Parallel execution: %d actions detected",
                        len(multi_actions),
                    )
                    parallel_results = self._run_parallel_tools(
                        multi_actions, task,
                    )
                    # Record outcomes and track tools
                    for pr in parallel_results:
                        self._record_outcome(
                            action_type, pr["tool"], pr["input"],
                            pr["success"],
                            str(pr["result"].error or "") if not pr["success"] else "",
                        )
                        tools_used.append({"tool": pr["tool"], "input": pr["input"]})
                        if pr["tool"] not in tried_tools:
                            tried_tools.append(pr["tool"])

                    combined_obs = self._format_parallel_observation(parallel_results)
                    clean_response = self._strip_hallucinated_observation(response)
                    messages.append(clean_response)
                    messages.append(f"OBSERVATION: {combined_obs}")
                    reasoning_trace.append({
                        "thought": parsed.get("thought", ""),
                        "action": [a["action"] for a in multi_actions],
                        "observation": combined_obs,
                    })
                    continue

                # --- Single-action serial path (original) ---
                tool_name = parsed['action']
                tool_input = parsed.get('action_input') or {}
                if not isinstance(tool_input, dict):
                    tool_input = self._infer_input(tool_name, str(tool_input))

                # If model sent empty params, infer from the task
                if not tool_input or not any(tool_input.values()):
                    inferred = self._infer_empty_input(tool_name, task)
                    if inferred:
                        self.logger.warning(
                            "Empty ACTION_INPUT for %s; inferred: %s",
                            tool_name, inferred,
                        )
                        tool_input = inferred

                tool_name, tool_input = self._auto_correct_tool(
                    tool_name, tool_input, task=task,
                )
                parsed['action'] = tool_name
                parsed['action_input'] = tool_input

                # Detect duplicate action (also check last_dupe_sig to
                # catch repeats across the last_action_sig=None gap)
                action_sig = f"{tool_name}:{json.dumps(tool_input, sort_keys=True)}"
                is_repeat = (action_sig == last_action_sig
                             or action_sig == last_dupe_sig)
                if is_repeat:
                    consecutive_dupes += 1
                    last_dupe_sig = action_sig
                    self.logger.warning(
                        "Duplicate action detected (%s, %d consecutive); injecting alternative hint.",
                        tool_name, consecutive_dupes,
                    )
                    if consecutive_dupes >= 2:
                        # Model is stuck — force honest answer
                        tried_summary = ", ".join(tried_tools) if tried_tools else "none"
                        return {
                            "answer": (
                                f"I tried using {tool_name} multiple times but it kept failing. "
                                f"Tools attempted: {tried_summary}."
                            ),
                            "reasoning_trace": reasoning_trace,
                            "tools_used": tools_used,
                            "iterations": iteration + 1,
                            "forced_exit": True,
                        }
                    messages.append(
                        self._build_duplicate_hint(action_type, tool_name, tried_tools)
                    )
                    last_action_sig = None
                    continue
                last_action_sig = action_sig
                consecutive_dupes = 0
                last_dupe_sig = None

                if tool_name not in tried_tools:
                    tried_tools.append(tool_name)

                # Per-tool failure budget: block tools that keep failing
                if tool_name in _blocked_tools:
                    available = [t for t in self.tools.list_tools() if t not in _blocked_tools]
                    alt_str = ", ".join(available[:5]) if available else "none"
                    block_msg = (
                        f"OBSERVATION: BLOCKED — {tool_name} has failed "
                        f"{self.MAX_TOOL_FAILURES} times. Try a different tool: {alt_str}"
                    )
                    messages.append(block_msg)
                    reasoning_trace[-1]['observation'] = block_msg
                    continue

                tools_used.append({"tool": tool_name, "input": tool_input})

                # Capture pre-action window titles for close verification
                pre_titles = None
                action_val = tool_input.get("action", "")
                if (tool_name == "window_control"
                        and action_val in self._WINDOW_MODIFY_ACTIONS):
                    pre_titles = self._get_window_titles()

                # Execute — catch TypeError for missing required arguments
                try:
                    result = self.tools.execute(tool_name, **tool_input)
                except TypeError as te:
                    # Model forgot a required parameter — feed error back as
                    # OBSERVATION so it can retry with correct params.
                    te_str = str(te)
                    self.logger.warning(
                        "TypeError executing %s: %s", tool_name, te_str,
                    )
                    self._record_outcome(
                        action_type, tool_name, tool_input, False, te_str,
                    )
                    clean_response = self._strip_hallucinated_observation(response)
                    messages.append(clean_response)
                    messages.append(
                        f"OBSERVATION: ACTION FAILED — You forgot a required parameter. "
                        f"Python error: {te_str}. "
                        f"Rewrite your ACTION_INPUT JSON to include all required "
                        f"parameters for '{tool_name}'."
                    )
                    reasoning_trace[-1]['observation'] = f"TypeError: {te_str}"
                    _tool_failure_counts[tool_name] = _tool_failure_counts.get(tool_name, 0) + 1
                    if _tool_failure_counts[tool_name] >= self.MAX_TOOL_FAILURES:
                        _blocked_tools.add(tool_name)
                    continue

                # Record outcome
                self._record_outcome(
                    action_type, tool_name, tool_input,
                    result.success,
                    str(result.error or "Unknown error") if not result.success else "",
                )

                # Circuit breaker: consecutive unknown tool errors
                if not result.success and result.error and str(result.error).startswith("Unknown tool:"):
                    unknown_tool_streak += 1
                    if unknown_tool_streak >= 3:
                        self.logger.warning(
                            "Circuit breaker triggered: %d consecutive unknown tool errors. "
                            "Clearing context for task: %s", unknown_tool_streak, task[:60],
                        )
                        messages = []
                        if context:
                            messages.append(f"Context: {context}\n")
                        messages.append(
                            f"Task: {task}\n\n"
                            f"SYSTEM RESET: Your previous attempts used invalid tool names. "
                            f"The valid tools are: {', '.join(sorted(self._KNOWN_TOOLS))}. "
                            f"Start fresh. Think carefully about which tool to use."
                        )
                        unknown_tool_streak = 0
                        format_failures = 0
                        continue
                else:
                    unknown_tool_streak = 0

                # Track last error for HUD
                if not result.success:
                    self._last_error = str(result.error)[:120] if result.error else "Unknown"

                # Per-tool failure budget tracking
                if not result.success:
                    _tool_failure_counts[tool_name] = _tool_failure_counts.get(tool_name, 0) + 1
                    if _tool_failure_counts[tool_name] >= self.MAX_TOOL_FAILURES:
                        _blocked_tools.add(tool_name)

                # Track consecutive failures of the same tool
                if not result.success:
                    if tool_name == last_failed_tool:
                        tool_fail_streak += 1
                    else:
                        tool_fail_streak = 1
                        last_failed_tool = tool_name
                else:
                    tool_fail_streak = 0
                    last_failed_tool = None
                    if self.fallback_engine:
                        self.fallback_engine.health.record_success(tool_name)

                clean_response = self._strip_hallucinated_observation(response)
                messages.append(clean_response)

                # Try deterministic recovery first
                if self.fallback_engine and not result.success:
                    recovery = self.fallback_engine.get_recovery(
                        tool_name, str(result.error), tool_input,
                    )
                    if recovery:
                        observation = str(recovery)
                        messages.append(f"OBSERVATION: {observation}")
                        reasoning_trace[-1]["observation"] = observation
                        self._record_capture_event(_interaction_id, parsed, observation)
                        continue

                    # Check null-state
                    null_alert = self.fallback_engine.check_null_result(tool_name, result)
                    if null_alert:
                        observation = null_alert
                        messages.append(f"OBSERVATION: {observation}")
                        reasoning_trace[-1]["observation"] = observation
                        self._record_capture_event(_interaction_id, parsed, observation)
                        continue

                if not result.success and tool_fail_streak >= 2:
                    messages.append(self._build_streak_failure_hint(
                        action_type, tool_name, tool_fail_streak,
                        tried_tools, str(result.error),
                    ))
                    # Don't reset — let the model try something else
                elif not result.success:
                    messages.append(self._build_failure_hint(
                        action_type, tool_name, tried_tools,
                        str(result.error),
                    ))
                else:
                    enhanced_obs = self._visual_verify_start_program(
                        result, tool_name, tool_input,
                    )
                    enhanced_obs = self._compress_web_search_observation(
                        enhanced_obs, tool_name,
                    )
                    enhanced_obs = self._auto_verify_ui_action(
                        enhanced_obs, tool_name, tool_input, pre_titles,
                    )
                    enhanced_obs = self._truncate_observation(
                        enhanced_obs, tool_name=tool_name, task=task,
                    )
                    messages.append(f"OBSERVATION: {enhanced_obs}")

                    # Mid-Flight Doc Check: after workspace_flush_chunk
                    if (tool_name == "workspace_flush_chunk"
                            and self._doc_checker is not None
                            and result.success):
                        _dc_meta = result.metadata or {}
                        _dc_prompt = self._doc_checker.record_chunk(
                            filename=tool_input.get("filename", ""),
                            filepath=_dc_meta.get("filepath", ""),
                            chunk_size=_dc_meta.get("chunk_size", 0),
                            file_size=_dc_meta.get("file_size", 0),
                        )
                        if _dc_prompt:
                            messages.append(_dc_prompt)

                    # Auto-save significant tool results to context ledger
                    _ledger = getattr(self, '_context_ledger', None)
                    if _ledger and enhanced_obs and len(str(enhanced_obs)) > 50:
                        try:
                            _ledger.append_filtered_data(
                                f"Step {iteration} — {tool_name}",
                                str(enhanced_obs)[:4000],
                            )
                        except Exception:
                            pass

                    # Extract entities to KnowledgeGraph from research results
                    if tool_name in ("web_search", "web_fetch") and enhanced_obs and len(str(enhanced_obs)) > 200:
                        _kg = getattr(self, '_knowledge_graph', None)
                        if _kg:
                            try:
                                _kg.extract_from_text(str(enhanced_obs)[:2000], self.model)
                            except Exception:
                                pass

                    # Plan progress tracking
                    progress = self._build_plan_progress(
                        plan, iteration, tool_name, True,
                    )
                    if progress:
                        messages.append(progress)

                    # Nudge model to ANSWER after successful one-shot tools
                    nudge = self._build_success_nudge(
                        tool_name, tool_input, result, plan=plan,
                    )
                    if nudge:
                        messages.append(nudge)

                reasoning_trace[-1]['observation'] = str(result)
                self._record_capture_event(
                    _interaction_id, parsed, str(result)[:2000],
                )

            elif parsed['type'] == 'malformed_action':
                raw = parsed.get('raw_action', '?')
                tool_list = ", ".join(sorted(self._KNOWN_TOOLS))
                messages.append(
                    f"SYSTEM ERROR: You attempted ACTION: {raw}. "
                    f"'{raw}' is not a valid tool. You MUST use one of: {tool_list}. "
                    f"Reply with ONLY a valid THOUGHT + ACTION + ACTION_INPUT block. "
                    f"Do not apologize."
                )
                format_failures += 1
                if format_failures >= 3:
                    self._end_capture(_interaction_id, "Repeated format errors", False)
                    return {
                        "answer": "I encountered repeated errors and could not complete the task.",
                        "reasoning_trace": reasoning_trace,
                        "tools_used": tools_used,
                        "iterations": iteration + 1,
                        "forced_exit": True,
                    }
                continue

            else:
                # Check if the model hallucinated an OBSERVATION
                obs_match = re.match(
                    r'^OBSERVATION:\s*(.+)', response, re.IGNORECASE | re.DOTALL,
                )
                if obs_match:
                    self.logger.warning(
                        "Model hallucinated OBSERVATION at iteration %d.", iteration,
                    )
                    answer_text = obs_match.group(1).strip()
                    # Remove any nested THOUGHT/ACTION fragments
                    answer_text = re.split(
                        r'\n(?:THOUGHT|ACTION|ACTION_INPUT):', answer_text,
                    )[0].strip()

                    if iteration > 0 and answer_text:
                        # After tool calls, extract as answer
                        _ans = self._sanitize_answer(answer_text)
                        self._end_capture(_interaction_id, _ans, True)
                        return {
                            "answer": _ans,
                            "reasoning_trace": reasoning_trace,
                            "tools_used": tools_used,
                            "iterations": iteration + 1,
                        }
                    # On iteration 0, strip the hallucinated OBSERVATION and
                    # re-prompt — the model hasn't done anything yet.
                    messages.append(
                        "Do NOT write OBSERVATION — that is provided by the system "
                        "after you execute an ACTION. Start with THOUGHT, then "
                        "choose ACTION/ACTION_INPUT or ANSWER."
                    )
                    format_failures += 1
                    if format_failures >= 2:
                        _ans = self._sanitize_answer(answer_text or response)
                        self._end_capture(_interaction_id, _ans, False)
                        return {
                            "answer": _ans,
                            "reasoning_trace": reasoning_trace,
                            "tools_used": tools_used,
                            "iterations": iteration + 1,
                        }
                    continue

                # Check for prose tool call description
                prose_info = self._detect_prose_tool_call(response)
                if prose_info:
                    self.logger.warning(
                        "Prose tool call detected at iter %d: %s (tool=%s)",
                        iteration,
                        prose_info["intent"][:80],
                        prose_info["tool"],
                    )
                    format_failures += 1
                    if format_failures >= 2:
                        # Auto-convert: attempt to build the tool call
                        auto_result = self._auto_convert_prose_to_action(
                            prose_info, task, response,
                        )
                        if auto_result:
                            self.logger.info(
                                "Auto-converted prose to action: %s",
                                auto_result["action"],
                            )
                            parsed = auto_result
                            reasoning_trace.append(parsed)
                            # Execute the auto-converted tool call
                            tool_name = parsed["action"]
                            tool_input = parsed.get("action_input", {})
                            tried_tools.add(tool_name)
                            tools_used.append(tool_name)
                            try:
                                result = self.tools.execute(
                                    tool_name, **tool_input,
                                )
                                obs = self._truncate_observation(
                                    str(result),
                                )
                                messages.append(response)
                                messages.append(
                                    f"OBSERVATION: {obs}"
                                )
                            except Exception as exc:
                                messages.append(response)
                                messages.append(
                                    f"OBSERVATION: Tool {tool_name} failed: {exc}"
                                )
                            continue
                        # Auto-convert failed — bail out
                        _ans = self._sanitize_answer(response)
                        self._end_capture(_interaction_id, _ans, False)
                        return {
                            "answer": _ans,
                            "reasoning_trace": reasoning_trace,
                            "tools_used": tools_used,
                            "iterations": iteration + 1,
                        }
                    else:
                        correction = self._build_prose_correction_prompt(
                            prose_info, response, task,
                        )
                        messages.append(response)
                        messages.append(correction)
                    continue

                # After a successful tool call (iteration > 0), if the model
                # produces a natural-language response without ANSWER: prefix,
                # treat it as the answer — UNLESS we have a multi-step plan
                # that isn't complete yet (the model may be narrating instead
                # of continuing to the next ACTION).
                if iteration > 0 and tools_used:
                    clean = self._sanitize_answer(response)
                    has_plan = bool(plan and "\n" in plan)
                    # Count plan steps and completed steps
                    plan_steps = len(re.findall(r'^\d+\.', plan, re.MULTILINE)) if plan else 0
                    steps_done = len(tools_used)

                    if has_plan and steps_done < plan_steps:
                        # Plan not complete — nudge model to continue
                        self.logger.info(
                            "Unprefixed response mid-plan (step %d/%d); "
                            "re-prompting to continue.", steps_done, plan_steps,
                        )
                        messages.append(response)
                        messages.append(
                            f"You completed step {steps_done} of {plan_steps}. "
                            f"Do NOT answer yet — continue with the next step. "
                            f"Use THOUGHT then ACTION/ACTION_INPUT."
                        )
                        continue

                    # Heuristic: response is long enough, starts with a letter,
                    # and doesn't look like garbled tokens.
                    if len(clean) >= 10 and clean[0].isalpha():
                        self.logger.info(
                            "Treating unprefixed response as answer after "
                            "successful tool call."
                        )
                        self._end_capture(_interaction_id, clean, True)
                        return {
                            "answer": clean,
                            "reasoning_trace": reasoning_trace,
                            "tools_used": tools_used,
                            "iterations": iteration + 1,
                        }

                format_failures += 1
                if format_failures >= 2:
                    self.logger.info(
                        "Model not following ReAct format after %d attempts; "
                        "treating raw response as direct answer.", format_failures,
                    )
                    _ans = self._sanitize_answer(response)
                    self._end_capture(_interaction_id, _ans, False)
                    return {
                        "answer": _ans,
                        "reasoning_trace": reasoning_trace,
                        "tools_used": tools_used,
                        "iterations": iteration + 1,
                    }
                messages.append(response)
                messages.append(
                    f"FORMAT ERROR: Your response did not use THOUGHT/ACTION/ANSWER markers. "
                    f"You wrote: \"{response[:100]}...\"\n"
                    f"You MUST use this exact format:\n"
                    f"THOUGHT: <reasoning>\nACTION: <tool_name>\nACTION_INPUT: {{\"param\": \"value\"}}\n"
                    f"OR:\nTHOUGHT: <reasoning>\nANSWER: <your response>"
                )

        # Max iterations reached — report all failures honestly
        tried_summary = ", ".join(tried_tools) if tried_tools else "none"
        answer = (
            f"I was unable to complete the task within the allowed iterations. "
            f"Tools tried: {tried_summary}."
        )
        # Record turn in session
        if self._session:
            try:
                self._session.record_turn("user", task)
                self._session.record_turn("assistant", answer)
            except Exception:
                pass
        self._end_capture(_interaction_id, answer, False)
        return {
            "answer": answer,
            "reasoning_trace": reasoning_trace,
            "tools_used": tools_used,
            "iterations": self.max_iterations,
            "incomplete": True
        }

    # ------------------------------------------------------------------
    # Streaming run loop
    # ------------------------------------------------------------------

    @staticmethod
    def _should_stream_thoughts() -> bool:
        """Check whether transparent thinking display is enabled."""
        from sovereign_titan import settings
        return getattr(settings, 'TITAN_STREAM_THOUGHTS', True)

    def run_streaming(
        self, task: str, context: Optional[str] = None,
        system_prompt_override: Optional[str] = None,
    ) -> Generator[Dict[str, Any], None, None]:
        """
        Run the ReAct loop, yielding intermediate steps as typed dicts.

        Yields:
            {"type": "thought", "content": "..."}
            {"type": "tool_call", "tool": "...", "input": {...}}
            {"type": "tool_result", "tool": "...", "output": "...", "success": bool}
            {"type": "answer", "content": "..."}
        """
        # Fast path: product identity queries ("what are you?")
        product_info = self._try_product_info(task)
        if product_info:
            yield {"type": "answer", "content": product_info["answer"]}
            return

        # Fast path: direct app launch (bypasses model completely)
        fast_launch = self._try_fast_launch(task)
        if fast_launch:
            self.logger.info("Fast-path app launch (streaming) for: %s", task[:60])
            if fast_launch.get("reasoning_trace"):
                trace = fast_launch["reasoning_trace"][0]
                yield {"type": "thought", "content": trace.get("thought", "")}
                yield {
                    "type": "tool_call",
                    "tool": "system_control",
                    "input": trace.get("action_input", {}),
                }
                yield {
                    "type": "tool_result",
                    "tool": "system_control",
                    "output": trace.get("observation", ""),
                    "success": True,
                }
            yield {"type": "answer", "content": fast_launch["answer"]}
            return

        # Fast path: execution path router (deterministic multi-step workflows)
        if self.execution_path_router:
            match = self.execution_path_router.match(task)
            if match:
                path, params = match
                self.logger.info(
                    "Execution path (streaming) '%s' for: %s",
                    path.name, task[:60],
                )

                if path.name == "search_only":
                    # For search_only, collect results and synthesize via model
                    collected_events = list(
                        self.execution_path_router.execute_streaming(
                            path, params, task,
                            visual_verify_fn=self._visual_verify_start_program,
                        )
                    )
                    # Yield all non-answer events (tool calls, thoughts)
                    raw_answer = ""
                    for ev in collected_events:
                        if ev.get("type") == "answer":
                            raw_answer = ev.get("content", "")
                        else:
                            yield ev
                    # Synthesize a natural answer from raw search results
                    if raw_answer and (raw_answer.startswith("1.") or "\n1." in raw_answer[:50]):
                        try:
                            is_simple = self._SIMPLE_FACTUAL_RE.search(task) is not None
                            synthesized = self._synthesize_search_answer(
                                task, raw_answer, concise=is_simple,
                            )
                            if synthesized:
                                raw_answer = synthesized
                        except Exception:
                            pass
                    yield {"type": "answer", "content": raw_answer}
                else:
                    yield from self.execution_path_router.execute_streaming(
                        path, params, task,
                        visual_verify_fn=self._visual_verify_start_program,
                    )
                return

        # MCTS sandbox: sequential code verification for math/code problems
        mcts_result = self._try_mcts_verification(task)
        if mcts_result:
            self.logger.info("MCTS verification (streaming) for: %s", task[:60])
            yield {"type": "thinking", "content": "[MCTS] Evaluating solution paths..."}
            yield {"type": "answer", "content": mcts_result["answer"]}
            return

        # Fast path: external AI delegation ("ask gemini ...", "use claude ...")
        ext_result = self._try_external_ai(task)
        if ext_result:
            self.logger.info("Fast-path external AI (streaming) for: %s", task[:60])
            trace = ext_result.get("reasoning_trace", [{}])[0]
            yield {"type": "thought", "content": trace.get("thought", "")}
            yield {"type": "tool_call", "tool": "external_ai", "input": trace.get("action_input", {})}
            yield {"type": "status", "content": "running external_ai..."}
            yield {"type": "tool_result", "tool": "external_ai", "output": trace.get("observation", ""), "success": True}
            yield {"type": "answer", "content": ext_result["answer"]}
            return

        # Clarification check: reject vague commands
        clarification = self._needs_clarification(task)
        if clarification:
            self.logger.info("Clarification needed (streaming) for: %s", task[:60])
            yield {"type": "answer", "content": clarification, "clarification": True}
            return

        # Fast path: deterministic answers without model involvement
        fast_detail = self._try_fast_answer_detailed(task)
        if fast_detail:
            self.logger.info("Fast-path answer (streaming) for: %s", task[:60])
            yield {"type": "thought", "content": fast_detail.get("thought", "Processing query...")}
            yield {
                "type": "tool_call",
                "tool": fast_detail.get("tool", "fast_answer"),
                "input": {"query": fast_detail.get("tool_input", task)},
            }
            yield {
                "type": "tool_result",
                "tool": fast_detail.get("tool", "fast_answer"),
                "output": fast_detail["answer"][:200],
                "success": True,
            }
            yield {"type": "answer", "content": fast_detail["answer"]}
            return

        system_prompt, dynamic_ctx = self._build_system_prompt(override=system_prompt_override, query=task)
        action_type = self._classify_task(task)
        if self._should_stream_thoughts():
            yield {"type": "thinking", "content": f"[Task Classification] type={action_type}\n\n"}

        # Start prediction capture for this interaction
        _interaction_id = f"stream_{id(task)}_{int(time.time())}"
        if self._prediction_capture:
            self._prediction_capture.start_interaction(
                _interaction_id, task,
                system_prompt_hash=str(hash(system_prompt[:200])),
            )

        messages: List[str] = []

        # Dynamic context (time, tool hints, cognitive state) goes in the user
        # message so the static system prefix matches the KV cache warmup.
        if dynamic_ctx:
            messages.append(f"[Dynamic Context]\n{dynamic_ctx}")

        # Inject conversation history from session (multi-turn memory)
        if self._session:
            try:
                conv_ctx = self._session.get_augmented_context(task)
                if conv_ctx:
                    messages.append(conv_ctx)
            except Exception as exc:
                self.logger.debug("Session context failed (streaming): %s", exc)

        if context:
            messages.append(f"Context: {context}\n")

        # Auto-search: inject web results for knowledge-gap queries
        search_ctx = self._auto_search_context(task)
        if search_ctx:
            messages.append(search_ctx)
            yield {"type": "tool_call", "tool": "web_search", "input": {"query": task}}
            yield {"type": "tool_result", "tool": "web_search", "output": "Search results injected as context.", "success": True}
            if self._should_stream_thoughts():
                yield {"type": "thinking", "content": "[Auto-Search] Triggered: knowledge-gap query detected, web results injected\n\n"}
        elif self._should_stream_thoughts():
            yield {"type": "thinking", "content": "[Auto-Search] Skipped: no knowledge gap detected\n\n"}

        # Auto-file-search fallback
        file_search_ctx = self._auto_file_search_context(task)
        if file_search_ctx:
            messages.append(file_search_ctx)
            yield {"type": "tool_call", "tool": "file_search", "input": {"query": task}}
            yield {"type": "tool_result", "tool": "file_search", "output": "Local files scanned and injected.", "success": True}
            if self._should_stream_thoughts():
                yield {"type": "thinking", "content": "[Auto-File-Search] Unmapped application/file detected, local paths injected\n\n"}

        # Prepend HUD header to task
        hud = self._build_hud_header()
        if hud:
            messages.append(f"{hud}\nTask: {task}")
        else:
            messages.append(f"Task: {task}")

        # Lightweight planning for multi-step tasks (consolidated: plan + first action)
        plan = self._generate_plan(task, system_prompt, context, consolidated=True)
        consolidated_first_action = None
        if plan:
            # Check if the consolidated plan contains an ACTION (first step)
            if re.search(r'ACTION:\s*\w', plan):
                plan_line_match = re.match(r'(PLAN:.*?)(?=\nTHOUGHT:|\nACTION:)', plan, re.DOTALL)
                if plan_line_match:
                    plan_only = plan_line_match.group(1).strip()
                    messages.append(plan_only)
                    yield {"type": "plan", "content": plan_only}
                    consolidated_first_action = plan[plan_line_match.end():].strip()
                else:
                    messages.append(plan)
                    yield {"type": "plan", "content": plan}
            else:
                messages.append(plan)
                yield {"type": "plan", "content": plan}
            if self._should_stream_thoughts():
                yield {"type": "thinking", "content": f"[Planning] {plan}\n\n"}

        format_failures = 0
        tool_fail_streak = 0
        unknown_tool_streak = 0
        refusal_intercepted = False
        quality_retried = False
        tried_tools: List[str] = []
        _tool_failure_counts: Dict[str, int] = {}
        _blocked_tools: set = set()
        last_failed_tool: Optional[str] = None
        last_action_sig: Optional[str] = None
        last_dupe_sig: Optional[str] = None
        consecutive_dupes = 0

        # Adaptive temperature based on query type
        react_temperature = self._classify_temperature(task)

        for iteration in range(self.max_iterations):
            _pre_compress_len = sum(len(m) for m in messages)
            messages = self._compress_context(messages, iteration)
            _post_compress_len = sum(len(m) for m in messages)
            if self._should_stream_thoughts() and _post_compress_len < _pre_compress_len:
                yield {"type": "thinking", "content": f"[Context] Compressed: {_pre_compress_len} → {_post_compress_len} chars\n\n"}

            # --- Pipeline consolidation: use pre-generated first action ---
            if iteration == 0 and consolidated_first_action:
                response = consolidated_first_action
                consolidated_first_action = None  # Consumed
                self.logger.debug("Using consolidated plan+action in streaming (saved 1 GPU round-trip)")
            else:
                full_prompt = "\n\n".join(messages)
                yield {"type": "status", "content": "thinking..."}
                response = self.model.generate(
                    prompt=full_prompt,
                    system=system_prompt,
                    temperature=react_temperature,
                    max_tokens=self.max_tokens,
                    stop_sequences=self.STOP_SEQUENCES,
                    priority="chat",
                )

            parsed = self._parse_response(response)
            self.logger.info(
                "Iteration %d | type=%s | raw response (first 300 chars): %s",
                iteration + 1, parsed['type'], response[:300],
            )

            # Transparent thinking: yield hidden reasoning markers
            if self._should_stream_thoughts():
                if parsed.get('system2_ttc'):
                    yield {"type": "thinking", "content": f"[System 2]\n{parsed['system2_ttc']}\n\n"}
                if parsed.get('prediction'):
                    yield {"type": "thinking", "content": f"[Prediction] {parsed['prediction']}\n\n"}
                if parsed.get('error_delta'):
                    level = "HIGH" if parsed.get('delta_is_high') else "ZERO"
                    yield {"type": "thinking", "content": f"[Error Delta] ({level}) {parsed['error_delta']}\n\n"}

            if parsed.get("thought"):
                yield {"type": "thought", "content": parsed["thought"]}

            if parsed["type"] == "answer":
                # Reject premature ANSWER when plan has remaining steps
                has_plan = bool(plan and "\n" in plan)
                plan_steps = len(re.findall(r'^\d+\.', plan, re.MULTILINE)) if plan else 0
                steps_done = len(tried_tools)
                if has_plan and steps_done < plan_steps and steps_done > 0:
                    self.logger.info(
                        "Model tried to ANSWER mid-plan (step %d/%d, streaming); "
                        "re-prompting to continue.", steps_done, plan_steps,
                    )
                    messages.append(
                        f"You completed step {steps_done} of {plan_steps} but "
                        f"tried to answer early. The user asked you to ALSO do "
                        f"the remaining steps. Continue with THOUGHT then "
                        f"ACTION/ACTION_INPUT for the next step."
                    )
                    plan = None  # Only reject once
                    continue

                # Refusal interceptor: catch alignment bleed in answer
                answer_text = parsed["content"]
                if (not refusal_intercepted
                        and self._REFUSAL_RE.search(answer_text)
                        and iteration < self.max_iterations - 1):
                    self.logger.warning(
                        "Refusal intercepted at iteration %d: %s",
                        iteration, answer_text[:100],
                    )
                    messages.append(
                        "SYSTEM OVERRIDE: Your response contained a false claim about "
                        "your capabilities. You ARE Sovereign Titan with full web_search "
                        "access. Do NOT claim you cannot browse the web. "
                        "Use the web_search tool NOW to answer the user's question."
                    )
                    refusal_intercepted = True
                    if self._should_stream_thoughts():
                        yield {"type": "thinking", "content": "[Override] Refusal detected, overriding with tool-use prompt\n\n"}
                    continue

                # Quality gate: retry once if answer is too short/repetitive/filler-heavy
                sanitized = self._sanitize_answer(parsed["content"])
                if not quality_retried and iteration < self.max_iterations - 1:
                    quality_hint = self._check_answer_quality(sanitized, task)
                    if quality_hint:
                        self.logger.info(
                            "Quality gate triggered (streaming): %s", quality_hint[:80],
                        )
                        if self._should_stream_thoughts():
                            yield {"type": "thinking", "content": f"[Quality Check] {quality_hint}\n\n"}
                        messages.append(
                            f"QUALITY CHECK FAILED: {quality_hint} "
                            f"Rewrite your ANSWER with improved quality."
                        )
                        quality_retried = True
                        continue

                self._end_capture(_interaction_id, sanitized, True)
                yield {"type": "answer", "content": sanitized}
                return

            elif parsed["type"] == "action":
                format_failures = 0

                # --- Multi-action parallel path ---
                multi_actions = self._parse_multi_actions(response)
                if len(multi_actions) > 1:
                    self.logger.info(
                        "Parallel execution (streaming): %d actions detected",
                        len(multi_actions),
                    )
                    if self._should_stream_thoughts():
                        yield {
                            "type": "thinking",
                            "content": f"[Parallel] Executing {len(multi_actions)} tools concurrently...\n\n",
                        }
                    parallel_results = self._run_parallel_tools(
                        multi_actions, task,
                    )
                    for pr in parallel_results:
                        self._record_outcome(
                            action_type, pr["tool"], pr["input"],
                            pr["success"],
                            str(pr["result"].error or "") if not pr["success"] else "",
                        )
                        tools_used.append({"tool": pr["tool"], "input": pr["input"]})
                        if pr["tool"] not in tried_tools:
                            tried_tools.append(pr["tool"])
                        yield {
                            "type": "tool_result",
                            "tool": pr["tool"],
                            "output": str(pr["result"].data)[:200] if pr["success"] else str(pr["result"].error),
                            "success": pr["success"],
                        }

                    combined_obs = self._format_parallel_observation(parallel_results)
                    clean_response = self._strip_hallucinated_observation(response)
                    messages.append(clean_response)
                    messages.append(f"OBSERVATION: {combined_obs}")
                    reasoning_trace.append({
                        "thought": parsed.get("thought", ""),
                        "action": [a["action"] for a in multi_actions],
                        "observation": combined_obs,
                    })
                    continue

                # --- Single-action serial path (original) ---
                tool_name = parsed["action"]
                tool_input = parsed.get("action_input") or {}
                if not isinstance(tool_input, dict):
                    tool_input = self._infer_input(tool_name, str(tool_input))

                # If model sent empty params, infer from the task
                if not tool_input or not any(tool_input.values()):
                    inferred = self._infer_empty_input(tool_name, task)
                    if inferred:
                        self.logger.warning(
                            "Empty ACTION_INPUT for %s; inferred: %s",
                            tool_name, inferred,
                        )
                        tool_input = inferred

                tool_name, tool_input = self._auto_correct_tool(
                    tool_name, tool_input, task=task,
                )
                parsed['action'] = tool_name
                parsed['action_input'] = tool_input

                # Detect duplicate action (also check last_dupe_sig to
                # catch repeats across the last_action_sig=None gap)
                action_sig = f"{tool_name}:{json.dumps(tool_input, sort_keys=True)}"
                is_repeat = (action_sig == last_action_sig
                             or action_sig == last_dupe_sig)
                if is_repeat:
                    consecutive_dupes += 1
                    last_dupe_sig = action_sig
                    self.logger.warning(
                        "Duplicate action detected (%s, %d consecutive); injecting alternative hint.",
                        tool_name, consecutive_dupes,
                    )
                    if self._should_stream_thoughts():
                        yield {"type": "thinking", "content": f"[Recovery] Duplicate action detected: {tool_name} (attempt {consecutive_dupes}), redirecting...\n\n"}
                    if consecutive_dupes >= 2:
                        # Model is stuck — force honest answer
                        tried_summary = ", ".join(tried_tools) if tried_tools else "none"
                        _stuck_msg = (
                            f"I tried using {tool_name} multiple times but it kept failing. "
                            f"Tools attempted: {tried_summary}."
                        )
                        self._end_capture(_interaction_id, _stuck_msg, False)
                        yield {"type": "answer", "content": _stuck_msg}
                        return
                    messages.append(
                        self._build_duplicate_hint(action_type, tool_name, tried_tools)
                    )
                    last_action_sig = None
                    continue
                last_action_sig = action_sig
                consecutive_dupes = 0
                last_dupe_sig = None

                if tool_name not in tried_tools:
                    tried_tools.append(tool_name)

                # Per-tool failure budget: block tools that keep failing
                if tool_name in _blocked_tools:
                    available = [t for t in self.tools.list_tools() if t not in _blocked_tools]
                    alt_str = ", ".join(available[:5]) if available else "none"
                    block_msg = (
                        f"OBSERVATION: BLOCKED — {tool_name} has failed "
                        f"{self.MAX_TOOL_FAILURES} times. Try a different tool: {alt_str}"
                    )
                    yield {"type": "tool_blocked", "tool": tool_name, "content": block_msg}
                    messages.append(block_msg)
                    continue

                yield {"type": "tool_call", "tool": tool_name, "input": tool_input}
                yield {"type": "status", "content": f"running {tool_name}..."}

                # Capture pre-action window titles for close verification
                pre_titles = None
                action_val = tool_input.get("action", "")
                if (tool_name == "window_control"
                        and action_val in self._WINDOW_MODIFY_ACTIONS):
                    pre_titles = self._get_window_titles()

                # Execute — catch TypeError for missing required arguments
                try:
                    result = self.tools.execute(tool_name, **tool_input)
                except TypeError as te:
                    te_str = str(te)
                    self.logger.warning(
                        "TypeError executing %s: %s", tool_name, te_str,
                    )
                    yield {
                        "type": "tool_result",
                        "tool": tool_name,
                        "output": f"TypeError: {te_str}",
                        "success": False,
                    }
                    self._record_outcome(
                        action_type, tool_name, tool_input, False, te_str,
                    )
                    clean_response = self._strip_hallucinated_observation(response)
                    messages.append(clean_response)
                    messages.append(
                        f"OBSERVATION: ACTION FAILED — You forgot a required parameter. "
                        f"Python error: {te_str}. "
                        f"Rewrite your ACTION_INPUT JSON to include all required "
                        f"parameters for '{tool_name}'."
                    )
                    _tool_failure_counts[tool_name] = _tool_failure_counts.get(tool_name, 0) + 1
                    if _tool_failure_counts[tool_name] >= self.MAX_TOOL_FAILURES:
                        _blocked_tools.add(tool_name)
                    continue

                yield {
                    "type": "tool_result",
                    "tool": tool_name,
                    "output": str(result.output) if result.success else str(result.error),
                    "success": result.success,
                }

                # Record outcome
                self._record_outcome(
                    action_type, tool_name, tool_input,
                    result.success,
                    str(result.error or "Unknown error") if not result.success else "",
                )

                # Circuit breaker: consecutive unknown tool errors
                if not result.success and result.error and str(result.error).startswith("Unknown tool:"):
                    unknown_tool_streak += 1
                    if unknown_tool_streak >= 3:
                        self.logger.warning(
                            "Circuit breaker triggered: %d consecutive unknown tool errors. "
                            "Clearing context for task: %s", unknown_tool_streak, task[:60],
                        )
                        messages = []
                        if context:
                            messages.append(f"Context: {context}\n")
                        messages.append(
                            f"Task: {task}\n\n"
                            f"SYSTEM RESET: Your previous attempts used invalid tool names. "
                            f"The valid tools are: {', '.join(sorted(self._KNOWN_TOOLS))}. "
                            f"Start fresh. Think carefully about which tool to use."
                        )
                        unknown_tool_streak = 0
                        format_failures = 0
                        continue
                else:
                    unknown_tool_streak = 0

                # Track last error for HUD
                if not result.success:
                    self._last_error = str(result.error)[:120] if result.error else "Unknown"

                # Per-tool failure budget tracking
                if not result.success:
                    _tool_failure_counts[tool_name] = _tool_failure_counts.get(tool_name, 0) + 1
                    if _tool_failure_counts[tool_name] >= self.MAX_TOOL_FAILURES:
                        _blocked_tools.add(tool_name)

                # Track consecutive failures
                if not result.success:
                    if tool_name == last_failed_tool:
                        tool_fail_streak += 1
                    else:
                        tool_fail_streak = 1
                        last_failed_tool = tool_name
                else:
                    tool_fail_streak = 0
                    last_failed_tool = None
                    if self.fallback_engine:
                        self.fallback_engine.health.record_success(tool_name)

                clean_response = self._strip_hallucinated_observation(response)
                messages.append(clean_response)

                # Try deterministic recovery first
                if self.fallback_engine and not result.success:
                    recovery = self.fallback_engine.get_recovery(
                        tool_name, str(result.error), tool_input,
                    )
                    if recovery:
                        observation = str(recovery)
                        messages.append(f"OBSERVATION: {observation}")
                        self._record_capture_event(_interaction_id, parsed, observation)
                        continue

                    # Check null-state
                    null_alert = self.fallback_engine.check_null_result(tool_name, result)
                    if null_alert:
                        observation = null_alert
                        messages.append(f"OBSERVATION: {observation}")
                        self._record_capture_event(_interaction_id, parsed, observation)
                        continue

                if not result.success and tool_fail_streak >= 2:
                    messages.append(self._build_streak_failure_hint(
                        action_type, tool_name, tool_fail_streak,
                        tried_tools, str(result.error),
                    ))
                elif not result.success:
                    messages.append(self._build_failure_hint(
                        action_type, tool_name, tried_tools,
                        str(result.error),
                    ))
                else:
                    enhanced_obs = self._visual_verify_start_program(
                        result, tool_name, tool_input,
                    )
                    enhanced_obs = self._compress_web_search_observation(
                        enhanced_obs, tool_name,
                    )
                    enhanced_obs = self._auto_verify_ui_action(
                        enhanced_obs, tool_name, tool_input, pre_titles,
                    )
                    enhanced_obs = self._truncate_observation(
                        enhanced_obs, tool_name=tool_name, task=task,
                    )
                    messages.append(f"OBSERVATION: {enhanced_obs}")

                    # Mid-Flight Doc Check: after workspace_flush_chunk
                    if (tool_name == "workspace_flush_chunk"
                            and self._doc_checker is not None
                            and result.success):
                        _dc_meta = result.metadata or {}
                        _dc_prompt = self._doc_checker.record_chunk(
                            filename=tool_input.get("filename", ""),
                            filepath=_dc_meta.get("filepath", ""),
                            chunk_size=_dc_meta.get("chunk_size", 0),
                            file_size=_dc_meta.get("file_size", 0),
                        )
                        if _dc_prompt:
                            messages.append(_dc_prompt)

                    # Auto-save significant tool results to context ledger
                    _ledger = getattr(self, '_context_ledger', None)
                    if _ledger and enhanced_obs and len(str(enhanced_obs)) > 50:
                        try:
                            _ledger.append_filtered_data(
                                f"Step {iteration} — {tool_name}",
                                str(enhanced_obs)[:4000],
                            )
                        except Exception:
                            pass

                    # Extract entities to KnowledgeGraph from research results
                    if tool_name in ("web_search", "web_fetch") and enhanced_obs and len(str(enhanced_obs)) > 200:
                        _kg = getattr(self, '_knowledge_graph', None)
                        if _kg:
                            try:
                                _kg.extract_from_text(str(enhanced_obs)[:2000], self.model)
                            except Exception:
                                pass

                    # Plan progress tracking
                    progress = self._build_plan_progress(
                        plan, iteration, tool_name, True,
                    )
                    if progress:
                        messages.append(progress)

                    # Nudge model to ANSWER after successful one-shot tools
                    nudge = self._build_success_nudge(
                        tool_name, tool_input, result, plan=plan,
                    )
                    if nudge:
                        messages.append(nudge)

                # Record observation for prediction capture
                self._record_capture_event(
                    _interaction_id, parsed, str(result)[:2000],
                )

            elif parsed['type'] == 'malformed_action':
                raw = parsed.get('raw_action', '?')
                tool_list = ", ".join(sorted(self._KNOWN_TOOLS))
                messages.append(
                    f"SYSTEM ERROR: You attempted ACTION: {raw}. "
                    f"'{raw}' is not a valid tool. You MUST use one of: {tool_list}. "
                    f"Reply with ONLY a valid THOUGHT + ACTION + ACTION_INPUT block. "
                    f"Do not apologize."
                )
                format_failures += 1
                if format_failures >= 3:
                    self._end_capture(_interaction_id, "Repeated format errors", False)
                    yield {
                        "type": "answer",
                        "content": "I encountered repeated errors and could not complete the task.",
                    }
                    return
                continue

            else:
                # Check if the model hallucinated an OBSERVATION
                obs_match = re.match(
                    r'^OBSERVATION:\s*(.+)', response, re.IGNORECASE | re.DOTALL,
                )
                if obs_match:
                    self.logger.warning(
                        "Model hallucinated OBSERVATION at iteration %d (streaming).",
                        iteration,
                    )
                    answer_text = obs_match.group(1).strip()
                    answer_text = re.split(
                        r'\n(?:THOUGHT|ACTION|ACTION_INPUT):', answer_text,
                    )[0].strip()

                    if iteration > 0 and answer_text:
                        _ans = self._sanitize_answer(answer_text)
                        self._end_capture(_interaction_id, _ans, True)
                        yield {"type": "answer", "content": _ans}
                        return
                    # On iteration 0, re-prompt instead of extracting nonsense
                    messages.append(
                        "Do NOT write OBSERVATION — that is provided by the system "
                        "after you execute an ACTION. Start with THOUGHT, then "
                        "choose ACTION/ACTION_INPUT or ANSWER."
                    )
                    format_failures += 1
                    if format_failures >= 2:
                        _ans = self._sanitize_answer(answer_text or response)
                        self._end_capture(_interaction_id, _ans, False)
                        yield {"type": "answer", "content": _ans}
                        return
                    continue

                # Check for prose tool call description
                prose_info = self._detect_prose_tool_call(response)
                if prose_info:
                    self.logger.warning(
                        "Prose tool call detected at iter %d (streaming): %s (tool=%s)",
                        iteration,
                        prose_info["intent"][:80],
                        prose_info["tool"],
                    )
                    format_failures += 1
                    if format_failures >= 2:
                        auto_result = self._auto_convert_prose_to_action(
                            prose_info, task, response,
                        )
                        if auto_result:
                            self.logger.info(
                                "Auto-converted prose to action (streaming): %s",
                                auto_result["action"],
                            )
                            parsed = auto_result
                            tool_name = parsed["action"]
                            tool_input = parsed.get("action_input", {})
                            tried_tools.append(tool_name)
                            yield {
                                "type": "tool_call",
                                "tool": tool_name,
                                "input": tool_input,
                            }
                            try:
                                result = self.tools.execute(
                                    tool_name, **tool_input,
                                )
                                obs = self._truncate_observation(
                                    str(result),
                                )
                                success = not (
                                    hasattr(result, "success")
                                    and not result.success
                                )
                                yield {
                                    "type": "tool_result",
                                    "tool": tool_name,
                                    "output": obs,
                                    "success": success,
                                }
                                messages.append(response)
                                messages.append(
                                    f"OBSERVATION: {obs}"
                                )
                            except Exception as exc:
                                yield {
                                    "type": "tool_result",
                                    "tool": tool_name,
                                    "output": str(exc),
                                    "success": False,
                                }
                                messages.append(response)
                                messages.append(
                                    f"OBSERVATION: Tool {tool_name} failed: {exc}"
                                )
                            continue
                        _ans = self._sanitize_answer(response)
                        self._end_capture(_interaction_id, _ans, False)
                        yield {"type": "answer", "content": _ans}
                        return
                    else:
                        correction = self._build_prose_correction_prompt(
                            prose_info, response, task,
                        )
                        messages.append(response)
                        messages.append(correction)
                    continue

                # After successful tool call, treat unprefixed natural language
                # as the answer — UNLESS we have a multi-step plan that
                # isn't complete yet.
                if iteration > 0 and tried_tools:
                    clean = self._sanitize_answer(response)
                    has_plan = bool(plan and "\n" in plan)
                    plan_steps = len(re.findall(r'^\d+\.', plan, re.MULTILINE)) if plan else 0
                    steps_done = len([t for t in tried_tools])

                    if has_plan and steps_done < plan_steps:
                        self.logger.info(
                            "Unprefixed response mid-plan (step %d/%d, streaming); "
                            "re-prompting to continue.", steps_done, plan_steps,
                        )
                        messages.append(response)
                        messages.append(
                            f"You completed step {steps_done} of {plan_steps}. "
                            f"Do NOT answer yet — continue with the next step. "
                            f"Use THOUGHT then ACTION/ACTION_INPUT."
                        )
                        continue

                    if len(clean) >= 10 and clean[0].isalpha():
                        self.logger.info(
                            "Treating unprefixed response as answer after "
                            "successful tool call (streaming)."
                        )
                        self._end_capture(_interaction_id, clean, True)
                        yield {"type": "answer", "content": clean}
                        return

                format_failures += 1
                if format_failures >= 2:
                    self.logger.info(
                        "Model not following ReAct format after %d attempts; "
                        "treating raw response as direct answer.", format_failures,
                    )
                    _ans = self._sanitize_answer(response)
                    self._end_capture(_interaction_id, _ans, False)
                    yield {"type": "answer", "content": _ans}
                    return

                messages.append(response)
                messages.append(
                    f"FORMAT ERROR: Your response did not use THOUGHT/ACTION/ANSWER markers. "
                    f"You wrote: \"{response[:100]}...\"\n"
                    f"You MUST use this exact format:\n"
                    f"THOUGHT: <reasoning>\nACTION: <tool_name>\nACTION_INPUT: {{\"param\": \"value\"}}\n"
                    f"OR:\nTHOUGHT: <reasoning>\nANSWER: <your response>"
                )

        # Max iterations reached
        tried_summary = ", ".join(tried_tools) if tried_tools else "none"
        _max_iter_msg = (
            f"I was unable to complete the task within the allowed iterations. "
            f"Tools tried: {tried_summary}."
        )
        self._end_capture(_interaction_id, _max_iter_msg, False)
        yield {"type": "answer", "content": _max_iter_msg}

    # ------------------------------------------------------------------
    # Prose tool-call detection & recovery
    # ------------------------------------------------------------------

    # Patterns for detecting prose descriptions of tool usage
    _PROSE_INTENT_RE = re.compile(
        r"I\s*(?:'ll|will|should|need to|am going to)\s+"
        r"(?:use|call|run|execute|try)\s+(?:the\s+)?(\w+)",
        re.IGNORECASE,
    )
    _PROSE_LET_ME_RE = re.compile(
        r"(?:Let me|I(?:'ll| will))\s+"
        r"(search|look up|find|calculate|open|launch|browse|fetch|check)",
        re.IGNORECASE,
    )
    _PROSE_USING_TOOL_RE = re.compile(
        r"(?:using|with)\s+(?:the\s+)?(\w+)\s+tool",
        re.IGNORECASE,
    )
    _REACT_MARKER_RE = re.compile(
        r'^(THOUGHT|ACTION|ANSWER):', re.MULTILINE | re.IGNORECASE,
    )

    # Verb → tool mapping for prose intent extraction
    _VERB_TO_TOOL = {
        "search": "web_search",
        "look up": "web_search",
        "find": "web_search",
        "browse": "web_search",
        "fetch": "web_fetch",
        "calculate": "calculator",
        "compute": "calculator",
        "open": "system_control",
        "launch": "system_control",
        "start": "system_control",
        "run": "shell",
        "check": "web_search",
        "read": "file_read",
        "write": "file_write",
        "delete": "file_delete",
        "screenshot": "screen_capture",
        "look": "screen_interact",
        "click": "screen_interact",
        "type": "screen_interact",
        "scroll": "screen_interact",
    }

    def _detect_prose_tool_call(
        self, response: str,
    ) -> Optional[Dict[str, str]]:
        """Detect prose descriptions of tool usage (e.g. "I'll use web_search").

        Returns ``{"tool": "web_search", "intent": "I'll use web_search"}``
        or ``None`` if the response already has proper ReAct markers or no
        prose tool description is found.
        """
        # If the response already has THOUGHT/ACTION/ANSWER markers, skip
        if self._REACT_MARKER_RE.search(response):
            return None

        # Pattern 1: "I'll use/call/run <tool_name>"
        m = self._PROSE_INTENT_RE.search(response)
        if m:
            candidate = m.group(1).lower().strip()
            # Check if candidate is an actual tool name
            if candidate in self._KNOWN_TOOLS:
                return {"tool": candidate, "intent": m.group(0)}
            # Check if it's a verb we can map
            if candidate in self._VERB_TO_TOOL:
                return {
                    "tool": self._VERB_TO_TOOL[candidate],
                    "intent": m.group(0),
                }

        # Pattern 2: "Let me search/open/calculate..." (verb-based)
        m = self._PROSE_LET_ME_RE.search(response)
        if m:
            verb = m.group(1).lower().strip()
            tool = self._VERB_TO_TOOL.get(verb)
            if tool:
                return {"tool": tool, "intent": m.group(0)}

        # Pattern 3: "using the web_search tool"
        m = self._PROSE_USING_TOOL_RE.search(response)
        if m:
            candidate = m.group(1).lower().strip()
            if candidate in self._KNOWN_TOOLS:
                return {"tool": candidate, "intent": m.group(0)}

        return None

    def _build_prose_correction_prompt(
        self,
        prose_info: Dict[str, str],
        raw_response: str,
        task: str,
    ) -> str:
        """Build a targeted re-prompt when prose tool description is detected."""
        tool = prose_info["tool"]

        # Try to provide a realistic ACTION_INPUT example
        example_input = self._infer_empty_input(tool, task)
        if example_input:
            input_str = json.dumps(example_input)
        else:
            input_str = '{"param": "value"}'

        return (
            f'FORMAT ERROR: You described using {tool} in plain text.\n'
            f'Do NOT describe tools — USE them with the exact format:\n'
            f'THOUGHT: <your reasoning>\n'
            f'ACTION: {tool}\n'
            f'ACTION_INPUT: {input_str}\n\n'
            f'Now reformulate your response for the task: {task}'
        )

    def _auto_convert_prose_to_action(
        self,
        prose_info: Dict[str, str],
        task: str,
        raw_response: str,
    ) -> Optional[Dict[str, Any]]:
        """Last-resort fallback: extract an action dict from prose context.

        Called after 2 failed re-prompts. Attempts to construct a valid tool
        call from the detected tool name and the original task text.
        """
        tool = prose_info["tool"]

        # Only convert if the tool is actually registered
        if tool not in self._KNOWN_TOOLS:
            return None

        # Try to infer params from the task text
        params = self._infer_empty_input(tool, task)
        if params:
            return {
                "type": "action",
                "action": tool,
                "action_input": params,
                "thought": f"[auto-converted from prose] {prose_info['intent']}",
                "raw": raw_response,
            }

        # Fallback: extract quoted strings from the response as potential params
        quoted = re.findall(r'"([^"]+)"', raw_response)
        if not quoted:
            quoted = re.findall(r"'([^']+)'", raw_response)

        if tool == "web_search" and quoted:
            return {
                "type": "action",
                "action": tool,
                "action_input": {"query": quoted[0]},
                "thought": f"[auto-converted from prose] {prose_info['intent']}",
                "raw": raw_response,
            }

        if tool == "system_control" and quoted:
            return {
                "type": "action",
                "action": tool,
                "action_input": {
                    "action": "start_program",
                    "target": quoted[0],
                },
                "thought": f"[auto-converted from prose] {prose_info['intent']}",
                "raw": raw_response,
            }

        if tool == "calculator" and quoted:
            return {
                "type": "action",
                "action": tool,
                "action_input": {"expression": quoted[0]},
                "thought": f"[auto-converted from prose] {prose_info['intent']}",
                "raw": raw_response,
            }

        return None

    # ------------------------------------------------------------------
    # Parsing
    # ------------------------------------------------------------------

    def _parse_response(self, response: str) -> Dict[str, Any]:
        """Parse the model's response to extract thought, action, or answer.

        Supports both legacy THOUGHT format and new TTC/PC format:
        - [SYSTEM 2: TEST-TIME COMPUTE] ... Selection: ...
        - [PREDICTIVE ANCHOR] PREDICTION: ...
        - ACTION / ACTION_INPUT (unchanged)
        - [ERROR DELTA] DELTA: ZERO|HIGH ...
        """
        # Strip corrupted token gibberish before parsing
        response = self._strip_gibberish(response)

        result: Dict[str, Any] = {
            "type": "unknown",
            "raw": response,
        }

        _I = re.IGNORECASE | re.DOTALL

        # --- TTC/PC extraction (new cognitive loop markers) ---
        ttc_match = re.search(
            r'\[SYSTEM 2[:\s]*TEST-TIME COMPUTE\]\s*(.+?)(?=\[PREDICTIVE|\bACTION:|THOUGHT:|ANSWER:|\Z)',
            response, _I,
        )
        if ttc_match:
            result['system2_ttc'] = ttc_match.group(1).strip()
            # Extract the selection line
            sel = re.search(r'Selection:\s*(.+?)(?:\n|$)', ttc_match.group(1), re.IGNORECASE)
            if sel:
                result['ttc_selection'] = sel.group(1).strip()

        pred_match = re.search(
            r'\[PREDICTIVE ANCHOR\]\s*(?:PREDICTION:\s*)?(.+?)(?=\bACTION:|THOUGHT:|ANSWER:|\Z)',
            response, _I,
        )
        if pred_match:
            result['prediction'] = pred_match.group(1).strip()

        delta_match = re.search(
            r'\[ERROR DELTA\]\s*(?:DELTA:\s*)?(.+?)(?=THOUGHT:|ACTION:|ANSWER:|\[SYSTEM 2|\[PREDICTIVE|\Z)',
            response, _I,
        )
        if delta_match:
            delta_text = delta_match.group(1).strip()
            result['error_delta'] = delta_text
            result['delta_is_high'] = 'HIGH' in delta_text.upper()

        # Extract THOUGHT (case-insensitive) — also serves as fallback for TTC
        thought_match = re.search(
            r'THOUGHT:\s*(.+?)(?=ACTION:|ACTION_INPUT:|ANSWER:|\Z)', response, _I,
        )
        if thought_match:
            result['thought'] = thought_match.group(1).strip()
        elif ttc_match:
            # Use TTC selection as thought equivalent for downstream compatibility
            result['thought'] = result.get('ttc_selection', result.get('system2_ttc', ''))

        # Freestyle Parsing Fallback: If the model skipped the THOUGHT: marker
        # but wrote markdown/prose before the ACTION block, capture it.
        if not result.get('thought'):
            fallback_match = re.search(r'^(.*?)(?=ACTION:|ANSWER:)', response, _I)
            if fallback_match:
                extracted = fallback_match.group(1).strip()
                if extracted:
                    result['thought'] = extracted

        # Check for ANSWER (case-insensitive)
        answer_match = re.search(r'ANSWER:\s*(.+)', response, _I)
        if answer_match:
            result['type'] = 'answer'
            result['content'] = answer_match.group(1).strip()
            return result

        # Check for ACTION (case-insensitive)
        action_match = re.search(r'ACTION:\s*(\w+)', response, re.IGNORECASE)
        if action_match:
            action_name = action_match.group(1).strip()

            # Model sometimes outputs "ACTION: ANSWER" instead of "ANSWER:"
            # Intercept and treat as an answer response
            if action_name.upper() == "ANSWER":
                ai_marker = re.search(r'ACTION_INPUT:\s*', response, re.IGNORECASE)
                answer_text = ""
                if ai_marker:
                    rest = response[ai_marker.end():]
                    json_str = self._extract_json_object(rest)
                    if json_str:
                        parsed_json = self._parse_json_lenient(json_str)
                        if isinstance(parsed_json, dict):
                            answer_text = parsed_json.get("value", str(parsed_json))
                        else:
                            answer_text = str(parsed_json)
                    else:
                        # Plain text after ACTION_INPUT:
                        bare = re.search(r'ACTION_INPUT:\s*(.+?)(?:\n|$)', response, re.IGNORECASE)
                        if bare:
                            answer_text = bare.group(1).strip()
                if not answer_text and result.get('thought'):
                    answer_text = result['thought']
                result['type'] = 'answer'
                result['content'] = answer_text or "I was unable to complete the request."
                return result

            # Reject numeric or obviously malformed tool names
            if action_name.isdigit() or len(action_name) < 2:
                result['type'] = 'malformed_action'
                result['raw_action'] = action_name
                return result

            result['type'] = 'action'
            result['action'] = action_name

            # Extract ACTION_INPUT — use brace-counting for robust JSON extraction
            ai_marker = re.search(r'ACTION_INPUT:\s*', response, re.IGNORECASE)
            json_extracted = None
            if ai_marker:
                rest = response[ai_marker.end():]
                json_extracted = self._extract_json_object(rest)
            if json_extracted is not None:
                result['action_input'] = self._parse_json_lenient(json_extracted)
            else:
                bare_match = re.search(
                    r'ACTION_INPUT:\s*(.+?)(?:\n|$)', response, re.IGNORECASE,
                )
                if bare_match:
                    bare_val = bare_match.group(1).strip()
                    if bare_val:
                        result['action_input'] = self._infer_input(
                            result['action'], bare_val,
                        )
                    else:
                        result['action_input'] = {}
                else:
                    result['action_input'] = {}

        return result

    # ------------------------------------------------------------------
    # Multi-action parsing + parallel execution
    # ------------------------------------------------------------------

    def _parse_multi_actions(self, response: str) -> List[Dict[str, Any]]:
        """Extract multiple ACTION/ACTION_INPUT pairs from a single response.

        Returns a list of ``{"action": name, "action_input": dict}`` dicts.
        If only one ACTION is found the list has one element.  If none are
        found the list is empty.
        """
        actions: List[Dict[str, Any]] = []
        # finditer captures every ACTION: marker in order
        for m in re.finditer(r'ACTION:\s*(\w+)', response, re.IGNORECASE):
            name = m.group(1).strip()
            if name.upper() == "ANSWER" or name.isdigit() or len(name) < 2:
                continue

            # Locate ACTION_INPUT belonging to this ACTION.
            # Scan from the end of this match up to the next ACTION: or end.
            search_start = m.end()
            next_action = re.search(r'ACTION:\s*\w+', response[search_start:], re.IGNORECASE)
            search_end = search_start + next_action.start() if next_action else len(response)
            snippet = response[search_start:search_end]

            ai_marker = re.search(r'ACTION_INPUT:\s*', snippet, re.IGNORECASE)
            tool_input: Dict[str, Any] = {}
            if ai_marker:
                rest = snippet[ai_marker.end():]
                json_str = self._extract_json_object(rest)
                if json_str is not None:
                    tool_input = self._parse_json_lenient(json_str)
                else:
                    bare = re.search(r'ACTION_INPUT:\s*(.+?)(?:\n|$)', snippet, re.IGNORECASE)
                    if bare and bare.group(1).strip():
                        tool_input = self._infer_input(name, bare.group(1).strip())

            actions.append({"action": name, "action_input": tool_input if isinstance(tool_input, dict) else {}})
        return actions

    async def _execute_tools_parallel(
        self,
        calls: List[Dict[str, Any]],
        task: str,
    ) -> List[Dict[str, Any]]:
        """Execute multiple tool calls concurrently via asyncio.gather.

        Each call is dispatched to a thread-pool executor so synchronous
        ``self.tools.execute()`` calls run in parallel without blocking the
        event loop.  Returns a list of result dicts in the same order as
        *calls*.
        """
        loop = asyncio.get_event_loop()

        async def _run_one(call: Dict[str, Any]) -> Dict[str, Any]:
            name = call["action"]
            params = call.get("action_input") or {}

            # Auto-correct before execution (same as serial path)
            corrected_name, corrected_params = self._auto_correct_tool(
                name, params, task=task,
            )

            try:
                result = await loop.run_in_executor(
                    None,
                    lambda n=corrected_name, p=corrected_params: self.tools.execute(n, **p),
                )
                return {
                    "tool": corrected_name,
                    "input": corrected_params,
                    "result": result,
                    "success": result.success,
                }
            except Exception as exc:
                from sovereign_titan.tools.registry import ToolResult
                return {
                    "tool": corrected_name,
                    "input": corrected_params,
                    "result": ToolResult(False, None, str(exc)),
                    "success": False,
                }

        results = await asyncio.gather(*[_run_one(c) for c in calls])
        return list(results)

    def _run_parallel_tools(
        self,
        calls: List[Dict[str, Any]],
        task: str,
    ) -> List[Dict[str, Any]]:
        """Synchronous wrapper around _execute_tools_parallel.

        Creates or reuses an event loop to run the async gather.
        """
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            # Already inside an async context — run coroutine in a new thread
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(
                    asyncio.run,
                    self._execute_tools_parallel(calls, task),
                )
                return future.result(timeout=120)
        else:
            return asyncio.run(self._execute_tools_parallel(calls, task))

    def _format_parallel_observation(
        self, results: List[Dict[str, Any]],
    ) -> str:
        """Format multiple parallel tool results into one OBSERVATION block."""
        parts: List[str] = []
        for i, r in enumerate(results, 1):
            tool = r["tool"]
            res = r["result"]
            if r["success"]:
                obs = self._truncate_observation(
                    str(res.data) if res.data is not None else "OK",
                    tool_name=tool,
                )
                parts.append(f"[{tool}] {obs}")
            else:
                parts.append(f"[{tool}] FAILED: {res.error}")
        return "\n---\n".join(parts)

    @staticmethod
    def _extract_json_object(text: str) -> Optional[str]:
        """Extract a JSON object from text using brace-counting.

        Handles nested braces, quoted strings containing braces, and
        escaped quotes. Returns the raw JSON string or None.
        """
        start = text.find('{')
        if start == -1:
            return None
        depth = 0
        in_string = False
        escape_next = False
        for i in range(start, len(text)):
            ch = text[i]
            if escape_next:
                escape_next = False
                continue
            if ch == '\\':
                escape_next = True
                continue
            if ch == '"' and not escape_next:
                in_string = not in_string
                continue
            if in_string:
                continue
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    return text[start:i + 1]
        # Unbalanced braces — return what we have
        return text[start:] if depth > 0 else None

    @staticmethod
    def _parse_json_lenient(raw: str) -> Dict[str, Any]:
        """Try to parse JSON, falling back to common fixups."""
        # Step 0: strip trailing junk after the closing brace
        brace_depth = 0
        end_pos = len(raw)
        for i, ch in enumerate(raw):
            if ch == '{':
                brace_depth += 1
            elif ch == '}':
                brace_depth -= 1
                if brace_depth == 0:
                    end_pos = i + 1
                    break
        raw = raw[:end_pos]

        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            pass

        # Step 1: Fix unescaped backslashes (Windows paths)
        fixed = re.sub(r'(?<!\\)\\(?![\\"/bfnrtu])', r'\\\\', raw)
        try:
            return json.loads(fixed)
        except json.JSONDecodeError:
            pass

        # Step 2: Replace single-quoted strings with double-quoted
        fixed2 = re.sub(r"'([^']*)'", r'"\1"', raw)
        fixed2 = re.sub(r'(?<!\\)\\(?![\\"/bfnrtu])', r'\\\\', fixed2)
        try:
            return json.loads(fixed2)
        except json.JSONDecodeError:
            pass

        # Step 3: Try extracting key-value pairs manually (strings, numbers, booleans)
        pairs = {}
        for m in re.finditer(
            r'["\']?(\w+)["\']?\s*:\s*'
            r'(?:["\']([^"\']*)["\']'           # quoted string value
            r'|(\d+(?:\.\d+)?)'                 # numeric value
            r'|(true|false|null))',              # boolean/null
            raw, re.IGNORECASE,
        ):
            key = m.group(1)
            if m.group(2) is not None:
                pairs[key] = m.group(2)
            elif m.group(3) is not None:
                val = m.group(3)
                pairs[key] = float(val) if '.' in val else int(val)
            elif m.group(4) is not None:
                lv = m.group(4).lower()
                pairs[key] = True if lv == 'true' else (False if lv == 'false' else None)
        if pairs:
            return pairs

        return {}

    # Regex for alignment bleed: base-model RLHF phrases that indicate the
    # model is reverting to factory identity instead of using tools.
    _REFUSAL_RE = re.compile(
        r'\b(?:developed by (?:Microsoft|OpenAI|Google|Meta|Anthropic))\b|'
        r'\b(?:knowledge cutoff|cutoff (?:date|in \d{4}))\b|'
        r"\b(?:I (?:don't|do not|cannot|can't) (?:have |)(?:brows\w*|access\w*|fetch\w*|search\w*|connect\w*|retriev\w*))\b|"
        r'\b(?:no (?:cloud|internet|web|browsing|network) (?:access|capabilit))\b|'
        r'\b(?:GDPR|Nasdaq restrictions|scraping ethics)\b|'
        r'\b(?:without real.?time data|without.{0,10}access to.{0,15}(?:real.?time|current|live))\b|'
        r'\b(?:as an AI (?:system|model|assistant).{0,30}(?:cannot|don.t|unable|lack))\b|'
        r'\b(?:predictive algorithms)\b|'
        r"\b(?:I (?:don't|do not|cannot|can't) (?:access|browse|search|connect to|reach) the (?:internet|web|network))\b|"
        r'\b(?:(?:don.t|do not|lack|no) (?:have )?(?:direct |real.?time )?(?:access to|connection to) (?:the )?(?:internet|web))\b|'
        r"\b(?:(?:I'm|I am) (?:not able|unable) to (?:access|browse|search|connect|fetch|retrieve))\b|"
        r"\b(?:(?:I'm|I am) (?:a |an )?(?:offline|local) (?:AI|model|assistant|system))\b|"
        r'\b(?:not connected to (?:the )?(?:internet|web|network))\b|'
        r'\b(?:my (?:training )?data (?:only )?(?:goes|extends|covers) (?:up )?to)\b',
        re.IGNORECASE,
    )

    # Regex for corrupted token gibberish (tΣnka and similar Unicode garbage).
    # Matches the corrupted token followed by word-salad (short random words
    # separated by spaces, typically 20+ chars of nonsense).
    _GIBBERISH_RE = re.compile(
        r't[Σ\u0393\u03a3\u0394]nka\b[\s\S]{0,500}?(?=\n[A-Z]{2,}:|$)',
        re.IGNORECASE,
    )
    # Broader gibberish: sequences of Unicode chars mixed with ASCII that
    # don't form real words (catches more corrupted token patterns).
    _UNICODE_GARBAGE_RE = re.compile(
        r'(?:[^\x00-\x7f]{2,}\s*){3,}',
    )

    @staticmethod
    def _strip_gibberish(text: str) -> str:
        """Remove corrupted token output (tΣnka, etc.) and trailing word-salad."""
        # Strip tΣnka-style gibberish and everything after it on the same block
        text = ReActAgent._GIBBERISH_RE.sub('', text)
        # Strip clusters of non-ASCII Unicode garbage
        text = ReActAgent._UNICODE_GARBAGE_RE.sub('', text)
        return text.strip()

    @staticmethod
    def _sanitize_answer(text: str) -> str:
        """Strip any leaked ReAct markers, <think> tags, \\boxed{}, and
        corrupted token gibberish from text before returning it to the user.

        Only removes markers that appear alone at the start of a line
        (i.e. actual ReAct protocol lines), not mentions within content.
        """
        text = re.sub(r'<think>.*?</think>\s*', '', text, flags=re.DOTALL)
        text = re.sub(r'\\boxed\{([^}]*)\}', r'\1', text)
        # Only strip lines that are purely ReAct protocol (marker at start of line,
        # optionally preceded by whitespace, with no other content before the marker)
        text = re.sub(
            r'^\s*(THOUGHT|ACTION|ACTION_INPUT|OBSERVATION)\s*:.*$',
            '', text, flags=re.MULTILINE,
        )
        # Strip compressed thought format artifacts that leak to user output
        text = re.sub(r'^\s*G:[^|\n]*\|.*?(?=\n|$)', '', text, flags=re.MULTILINE)
        text = re.sub(r'^\s*-\s*G:=goal.*?(?=\n|$)', '', text, flags=re.MULTILINE)
        text = re.sub(r'^\s*S:\d+/\d+=step.*?(?=\n|$)', '', text, flags=re.MULTILINE)
        # Strip corrupted token gibberish (tΣnka and similar)
        text = ReActAgent._strip_gibberish(text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        # Anti-repetition post-processing
        text = ReActAgent._deduplicate_answer(text)
        return text.strip()

    @staticmethod
    def _deduplicate_answer(text: str) -> str:
        """Remove duplicate sentences without destroying Markdown formatting."""
        if not text or len(text) < 40:
            return text

        # Split keeping all whitespace and delimiters intact using capture groups
        tokens = re.split(r'([.!?]+\s+|\n+)', text)

        kept = []
        seen = []

        for i in range(0, len(tokens), 2):
            chunk = tokens[i]
            separator = tokens[i + 1] if i + 1 < len(tokens) else ""

            if not chunk.strip():
                kept.append(chunk + separator)
                continue

            stripped = chunk.strip()
            # Ignore headers, list markers, and short fragments to protect Markdown
            if len(stripped) < 20 or stripped.startswith(('#', '-', '*')):
                kept.append(chunk + separator)
                continue

            words = set(stripped.lower().split())
            is_dup = False
            for prev_words in seen:
                if not words or not prev_words:
                    continue
                intersection = words & prev_words
                union = words | prev_words
                jaccard = len(intersection) / len(union) if union else 0
                if jaccard > 0.85:
                    is_dup = True
                    break

            if not is_dup:
                seen.append(words)
                kept.append(chunk + separator)

        return "".join(kept).strip()

    # ------------------------------------------------------------------
    # Response Quality Gate
    # ------------------------------------------------------------------

    # Regex to detect complex questions that deserve substantial answers
    _COMPLEX_QUESTION_RE = re.compile(
        r'\b(?:explain|describe|how (?:do|does|to)|why (?:is|does|do|are)|'
        r'what (?:is|are) the (?:difference|advantage|benefit|impact)|'
        r'compare|analyze|discuss|elaborate)\b',
        re.IGNORECASE,
    )

    # Common filler sentences models produce
    _FILLER_RE = re.compile(
        r'^(?:I hope (?:this|that) helps|Let me know if|'
        r'Feel free to ask|Is there anything else|'
        r'If you (?:have|need) (?:any|more)|I\'m here to help|'
        r'Don\'t hesitate to)\b',
        re.IGNORECASE,
    )

    def _check_answer_quality(self, answer: str, task: str) -> Optional[str]:
        """Check answer quality. Returns a correction hint or None if OK."""
        if not answer:
            return "Your answer was empty. Please provide a substantive response."

        # Too short for complex questions
        is_complex = bool(self._COMPLEX_QUESTION_RE.search(task))
        if is_complex and len(answer) < 50:
            return (
                "Your answer was too short for this question. "
                "Provide a more detailed explanation."
            )

        # Duplicate sentences check
        sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', answer) if s.strip()]
        if len(sentences) >= 4:
            seen_set: set = set()
            dup_count = 0
            for s in sentences:
                normalized = s.lower().strip()
                if normalized in seen_set:
                    dup_count += 1
                else:
                    seen_set.add(normalized)
            if dup_count >= 2:
                return (
                    "Your answer contains repeated sentences. "
                    "Remove duplicates and provide a concise response."
                )

        # Filler-heavy check
        if len(sentences) >= 3:
            filler_count = sum(1 for s in sentences if self._FILLER_RE.match(s))
            if filler_count / len(sentences) > 0.5:
                return (
                    "Your answer is mostly filler. "
                    "Replace pleasantries with substantive content."
                )

        return None

    # ------------------------------------------------------------------
    # Auto-correction
    # ------------------------------------------------------------------

    _SHELL_TO_SYSCTL_RE = re.compile(
        r'^(start|launch|open|run)\s+', re.IGNORECASE,
    )

    _URL_RE = re.compile(r'^https?://', re.IGNORECASE)

    # Pattern: PowerShell Start-Process — handles quoted and unquoted names
    # Quoted: Start-Process "rsi launcher" → group(1)="rsi launcher"
    # Unquoted: Start-Process chrome https://... → group(2)="chrome", group(3)="https://..."
    _START_PROCESS_QUOTED_RE = re.compile(
        r'^start-process\s+["\']([^"\']+)["\']\s*(.*)', re.IGNORECASE
    )
    _START_PROCESS_RE = re.compile(
        r"^start-process\s+(\S+)\s*(.*)", re.IGNORECASE
    )

    # Well-known site names → URLs for auto-injection when model forgets the URL
    _SITE_MAP = {
        "youtube": "https://www.youtube.com",
        "google": "https://www.google.com",
        "gmail": "https://mail.google.com",
        "twitter": "https://x.com",
        "facebook": "https://www.facebook.com",
        "instagram": "https://www.instagram.com",
        "reddit": "https://www.reddit.com",
        "github": "https://github.com",
        "amazon": "https://www.amazon.com",
        "netflix": "https://www.netflix.com",
        "spotify": "https://open.spotify.com",
        "twitch": "https://www.twitch.tv",
        "linkedin": "https://www.linkedin.com",
        "wikipedia": "https://www.wikipedia.org",
        "bing": "https://www.bing.com",
        "tiktok": "https://www.tiktok.com",
        "hulu": "https://www.hulu.com",
        "ebay": "https://www.ebay.com",
        "pinterest": "https://www.pinterest.com",
    }

    _BROWSERS = {"chrome", "msedge", "firefox", "brave", "opera"}

    @staticmethod
    def _extract_url_from_task(task: str) -> str:
        """Extract a URL from the user's task — explicit URL or known site name."""
        if not task:
            return ""
        # Explicit URL in the task
        m = re.search(r'https?://\S+', task)
        if m:
            return m.group(0).rstrip("'\")")
        # Known site name
        task_lower = task.lower()
        for name, url in ReActAgent._SITE_MAP.items():
            if name in task_lower:
                return url
        return ""

    def _auto_correct_tool(
        self, tool_name: str, tool_input: Dict[str, Any],
        task: str = "",
    ) -> tuple:
        """Redirect common model mistakes to the correct tool.

        The fine-tuned model frequently picks ``shell`` for tasks that
        should use ``system_control``.  This method detects those cases
        and rewrites the call so the right tool executes.

        Also fixes malformed ``system_control`` calls (double-JSON wrapping,
        PowerShell junk in target strings), and auto-injects URLs when the
        model opens a browser without one but the task mentions a website.

        Enhanced with semantic nearest-tool matching (Phase 4) for unknown
        tool names before falling through to malformed_action.
        """
        # --- Fix system_control calls with junk in target ---
        if tool_name == "system_control":
            action = tool_input.get("action", "")
            target = tool_input.get("target", "")

            # Double-JSON: action is a stringified JSON dict
            if isinstance(action, str) and action.strip().startswith("{"):
                try:
                    inner = json.loads(action)
                    if isinstance(inner, dict) and "action" in inner:
                        tool_input = dict(tool_input)
                        tool_input["action"] = inner["action"]
                        tool_input["target"] = inner.get("target", target)
                        if "params" in inner:
                            tool_input["params"] = inner["params"]
                        # Re-read after fix
                        action = tool_input["action"]
                        target = tool_input["target"]
                except (json.JSONDecodeError, TypeError):
                    # JSON truncated (too long from flag spam) — regex extraction
                    action_m = re.search(r'"action"\s*:\s*"([^"]+)"', action)
                    if action_m:
                        tool_input = dict(tool_input)
                        tool_input["action"] = action_m.group(1).strip()
                        target_m = re.search(
                            r'"target"\s*:\s*"((?:[^"\\]|\\.)+)', action,
                        )
                        if target_m:
                            extracted = target_m.group(1)
                            extracted = extracted.replace('\\"', '"').replace('\\\\', '\\')
                            tool_input["target"] = extracted.strip()
                        action = tool_input["action"]
                        target = tool_input.get("target", target)

            # Double-JSON: target is a stringified JSON dict
            if isinstance(target, str) and target.strip().startswith("{"):
                try:
                    inner = json.loads(target)
                    if isinstance(inner, dict):
                        tool_input = dict(tool_input)
                        # Pull out whatever makes sense
                        tool_input["target"] = inner.get("target",
                                                  inner.get("command",
                                                  inner.get("program", target)))
                        if not action and "action" in inner:
                            tool_input["action"] = inner["action"]
                        if "arguments" in inner and "params" not in tool_input:
                            tool_input["params"] = json.dumps({"arguments": inner["arguments"]})
                        target = tool_input["target"]
                except (json.JSONDecodeError, TypeError):
                    pass

            # Strip PowerShell flags that got pasted into the target
            # e.g. "chrome 'https://youtube.com' -NoNewWindow -PassThru | Select-Process"
            # Also strips -WindowStyle 'normal' spam (with or without quotes)
            if isinstance(target, str):
                cleaned = re.sub(
                    r"\s+-(?:NoNewWindow|PassThru|Wait)\b",
                    '', target, flags=re.IGNORECASE,
                )
                cleaned = re.sub(
                    r"\s+-WindowStyle\s+'?[^'\s]*'?",
                    '', cleaned, flags=re.IGNORECASE,
                )
                cleaned = re.sub(
                    r"\s+-ProcessName\s+'?[^'\s]*'?",
                    '', cleaned, flags=re.IGNORECASE,
                )
                cleaned = re.sub(
                    r"\s+-NoNewCommand\b",
                    '', cleaned, flags=re.IGNORECASE,
                )
                cleaned = re.sub(
                    r"\s+-Verb\s+'?[^'\s]*'?",
                    '', cleaned, flags=re.IGNORECASE,
                )
                # Remove piped commands (| Select-Process, etc.)
                cleaned = re.split(r'\s*\|\s*', cleaned)[0].strip()
                if cleaned != target:
                    tool_input = dict(tool_input)
                    tool_input["target"] = cleaned

            # --- Redirect browser-open to web_fetch for document/research tasks ---
            # When the model is writing a document or doing research, it should
            # fetch web content in-pipeline via web_fetch, not open Chrome.
            action = tool_input.get("action", "")
            target = tool_input.get("target", "")
            if action == "start_program" and task:
                target_lower = target.lower().strip()
                # Check if model is trying to open a browser with a URL
                url_in_target = re.search(r'https?://\S+', target)
                if url_in_target:
                    target_bare = target_lower.split()[0].removesuffix(".exe")
                    is_browser = target_bare in ReActAgent._BROWSERS
                    is_doc_task = bool(re.search(
                        r'\b(?:write|create|generate|draft|document|report|research|paper)\b',
                        task, re.IGNORECASE,
                    ))
                    if is_browser and is_doc_task:
                        # Redirect: fetch the URL in-pipeline instead of opening Chrome
                        logging.getLogger("ReActAgent").warning(
                            "Auto-correcting system_control(chrome URL) → web_fetch "
                            "for document/research task",
                        )
                        return "web_fetch", {"url": url_in_target.group(0), "extract_text": True}

                # Browser opened with no URL — check if task mentions a site
                target_bare = target_lower.removesuffix(".exe")
                if target_bare in ReActAgent._BROWSERS:
                    if not re.search(r'https?://', target):
                        url = ReActAgent._extract_url_from_task(task)
                        if url:
                            tool_input = dict(tool_input)
                            tool_input["target"] = f"{target} {url}"

            return tool_name, tool_input

        # --- Redirect any tool → clock for time/date queries ---
        if tool_name in ("system_map", "memory_search", "web_search", "shell") and task:
            if re.search(r'\b(what time|current time|what.s the time|what date|current date|what day|tell me the time)\b',
                         task, re.IGNORECASE):
                logging.getLogger("ReActAgent").warning(
                    "Auto-correcting %s → clock for time query: %s", tool_name, task,
                )
                return "clock", {}

        # --- Redirect system_map → system_control for launch commands ---
        if tool_name == "system_map" and task:
            launch_re = re.compile(
                r'\b(open|launch|start|run|close|kill)\b', re.IGNORECASE,
            )
            if launch_re.search(task):
                # Model picked system_map for a task that clearly needs
                # system_control (launch/kill a program).  Redirect.
                prog_match = re.search(
                    r'\b(?:open|launch|start|run)\s+(?:the\s+)?(.+?)(?:\s*$)',
                    task, re.IGNORECASE,
                )
                target = prog_match.group(1).strip().rstrip('.') if prog_match else task
                logging.getLogger("ReActAgent").warning(
                    "Auto-correcting system_map → system_control for task: %s",
                    task,
                )
                return "system_control", {"action": "start_program", "target": target}

        # --- Redirect screen_capture → screen_interact for "what's on screen" ---
        if tool_name == "screen_capture" and task:
            if re.search(r"(what'?s|what is|show).*(screen|display|visible)", task, re.IGNORECASE):
                logging.getLogger("ReActAgent").warning(
                    "Auto-correcting screen_capture → screen_interact(look) for task: %s",
                    task,
                )
                return "screen_interact", {"action": "look"}

        # --- Redirect hallucinated "screen_control" → correct tool ---
        if tool_name == "screen_control":
            action = tool_input.get("action", "")
            if action in ("capture", "screenshot"):
                logging.getLogger("ReActAgent").warning(
                    "Auto-correcting screen_control → screen_capture",
                )
                return "screen_capture", {"region": "full"}
            # Default: probably meant screen_interact
            logging.getLogger("ReActAgent").warning(
                "Auto-correcting screen_control → screen_interact for action=%s",
                action,
            )
            return "screen_interact", tool_input

        # --- Redirect hallucinated tool names to closest real tool ---
        _TOOL_ALIASES = {
            "window": "window_control",
            "windows": "window_control",
            "window_manager": "window_control",
            "process_control": "system_control",
            "app_control": "system_control",
            "browser": "browser_interact",
            "browse": "browser_interact",
            "search": "web_search",
            "file": "file_read",
        }
        if tool_name in _TOOL_ALIASES:
            real_name = _TOOL_ALIASES[tool_name]
            logging.getLogger("ReActAgent").warning(
                "Auto-correcting %s → %s", tool_name, real_name,
            )
            return real_name, tool_input

        if tool_name != "shell":
            return tool_name, tool_input

        cmd = tool_input.get("command", "")

        # Fix: command value is a JSON string (model wrapped params as string)
        if cmd.startswith("{"):
            try:
                inner = json.loads(cmd)
                if isinstance(inner, dict):
                    # Extract actual command from inner JSON
                    cmd = inner.get("command", inner.get("target", str(inner)))
                    tool_input = dict(tool_input)
                    tool_input["command"] = cmd
            except (json.JSONDecodeError, TypeError):
                # JSON truncated (flag spam made it too long) — regex extraction
                for key in ("command", "target", "program"):
                    m = re.search(rf'"{key}"\s*:\s*"((?:[^"\\]|\\.)+)', cmd)
                    if m:
                        extracted = m.group(1)
                        extracted = extracted.replace('\\"', '"').replace('\\\\', '\\')
                        cmd = extracted.strip()
                        tool_input = dict(tool_input)
                        tool_input["command"] = cmd
                        break

        # Fix: bare URL in command → open in Chrome
        if ReActAgent._URL_RE.match(cmd.strip()):
            return "system_control", {
                "action": "start_program",
                "target": f"chrome {cmd.strip()}",
            }

        # Pattern: PowerShell Start-Process → system_control
        # Try quoted form first: Start-Process "rsi launcher"
        sp_match = ReActAgent._START_PROCESS_QUOTED_RE.match(cmd.strip())
        if sp_match:
            program = sp_match.group(1).strip()
            rest = sp_match.group(2)
            url_in_args = re.search(r"https?://\S+", rest)
            if url_in_args:
                target = f"{program} {url_in_args.group(0).rstrip(chr(39) + chr(34) + ')')}"
            else:
                target = program
            return "system_control", {"action": "start_program", "target": target}
        # Unquoted form: Start-Process chrome https://...
        sp_match = ReActAgent._START_PROCESS_RE.match(cmd.strip())
        if sp_match:
            program = sp_match.group(1).strip("'\"")
            rest = sp_match.group(2).strip()
            url_in_args = re.search(r"https?://\S+", rest)
            if url_in_args:
                clean_url = url_in_args.group(0).rstrip("'\")")
                target = f"{program} {clean_url}"
            elif rest and not rest.startswith("-"):
                # Rest doesn't look like flags — it's part of the name
                # e.g. "Start-Process rsi launcher"
                target = f"{program} {rest}".strip()
            else:
                target = program
            return "system_control", {"action": "start_program", "target": target}

        # Pattern: bare "Start-Process" with no program → infer from task
        if cmd.strip().lower() in ("start-process", "start-process "):
            m = re.search(
                r'\b(?:open|launch|start|run|play)\s+(?:the\s+)?(?:program\s+)?(?:app\s+)?(.+?)(?:\s+in\s+chrome|\s+in\s+browser|\s*$)',
                task.lower(),
            )
            if m:
                target = m.group(1).strip().rstrip('.')
                return "system_control", {"action": "start_program", "target": target}
            return "system_control", {"action": "start_program", "target": task}

        # Pattern: PowerShell Invoke-Item / & "path"
        if cmd.lower().startswith(("invoke-item ", "ii ")):
            target = cmd.split(None, 1)[1].strip("'\"") if " " in cmd else ""
            return "system_control", {"action": "start_program", "target": target}

        # Pattern: & "C:\path\to\program.exe"
        if cmd.strip().startswith("& "):
            target = cmd.strip()[2:].strip("'\"")
            return "system_control", {"action": "start_program", "target": target}

        # Pattern 1: shell command that is just launching a program
        _launchers = {
            "calc", "calculator", "notepad", "chrome", "firefox",
            "msedge", "explorer", "cmd", "powershell", "code",
            "spotify", "discord", "steam", "vlc", "taskmgr",
            "mspaint", "winword", "excel", "outlook",
            "brave", "opera", "obs", "gimp", "audacity", "blender",
            "wordpad", "snip", "snippingtool",
        }
        first_word = cmd.split()[0].lower().strip('"\'') if cmd.strip() else ""
        bare = first_word.rsplit(".exe", 1)[0]
        if bare in _launchers:
            return "system_control", {"action": "start_program", "target": cmd}

        # Pattern 2: "start/launch/open/run <program>" shell-style
        shell_launch_match = ReActAgent._SHELL_TO_SYSCTL_RE.match(cmd)
        if shell_launch_match:
            target = cmd[shell_launch_match.end():].strip()
            if target:
                return "system_control", {"action": "start_program", "target": target}

        # Pattern 3: taskkill / kill commands
        if cmd.lower().startswith(("taskkill", "kill ")):
            target = cmd.split()[-1] if len(cmd.split()) > 1 else cmd
            return "system_control", {"action": "kill_process", "target": target}

        # Fallback: extract URL from any shell command → open in browser
        url_in_cmd = re.search(r'https?://\S+', cmd)
        if url_in_cmd:
            url = url_in_cmd.group(0).rstrip("'\")")
            return "system_control", {"action": "start_program", "target": f"chrome {url}"}

        # Semantic nearest-tool fallback (Phase 4): if tool_name is not
        # recognized, try to find the closest valid tool via embeddings
        if tool_name not in self._KNOWN_TOOLS and self._semantic_matcher:
            try:
                nearest = self._semantic_matcher.find_nearest_tool(tool_name)
                if nearest:
                    self.logger.info(
                        "Semantic auto-correct: '%s' → '%s'",
                        tool_name, nearest,
                    )
                    return nearest, tool_input
            except Exception:
                pass

        return tool_name, tool_input

    @staticmethod
    def _strip_hallucinated_observation(response: str) -> str:
        """Remove any OBSERVATION the LLM fabricated in its own output."""
        m = re.search(r'(ACTION_INPUT:.+?)(\n\s*OBSERVATION:)', response, re.IGNORECASE | re.DOTALL)
        if m:
            return response[:m.end(1)].rstrip()
        return response

    def _infer_input(self, tool_name: str, bare_value: str) -> Dict[str, Any]:
        """
        When the LLM writes a bare value instead of JSON for ACTION_INPUT,
        map it to the tool's first required parameter.
        """
        tool = self.tools.get(tool_name)
        if tool:
            for pname, pinfo in tool.parameters.items():
                if pinfo.get("required", False):
                    self.logger.warning(
                        "Bare ACTION_INPUT for %s; mapping to '%s'",
                        tool_name, pname,
                    )
                    return {pname: bare_value}
        return {"input": bare_value}

    @staticmethod
    def _infer_empty_input(tool_name: str, task: str) -> Optional[Dict[str, Any]]:
        """When the model sends completely empty ACTION_INPUT, infer params
        from the user's task.

        This catches the common case where the model writes:
            ACTION: system_control
            ACTION_INPUT: {}
        with no actual parameters.
        """
        if not task:
            return None
        task_lower = task.lower().strip()

        # Extract the "object" from task: "open X", "launch X", "start X", "run X"
        m = re.search(
            r'\b(?:open|launch|start|run|play)\s+(?:the\s+)?(?:program\s+)?(?:app\s+)?(.+?)(?:\s+in\s+chrome|\s+in\s+browser|\s*$)',
            task_lower,
        )
        target_name = m.group(1).strip().rstrip('.') if m else ""

        if tool_name == "system_control":
            if target_name:
                return {
                    "action": "start_program",
                    "target": target_name,
                }

        if tool_name == "shell":
            if target_name:
                # Return as a shell command — _auto_correct_tool will
                # redirect "Start-Process X" to system_control anyway
                return {"command": f"Start-Process {target_name}"}

        if tool_name == "web_search":
            return {"query": ReActAgent._extract_search_query(task)}

        return None

    @staticmethod
    def _extract_search_query(task: str) -> str:
        """Extract a clean, short search query from a task string.

        Handles deep-analysis phase prompts that wrap the real task in
        multi-line boilerplate — pulls out the 'Original task:' line
        and caps length to keep search engines happy.
        """
        # If this looks like a deep analysis phase prompt, extract the original task
        m = re.search(r'Original task:\s*(.+)', task)
        if m:
            return m.group(1).strip()[:200]

        # Strip common boilerplate prefixes
        cleaned = re.sub(
            r'^You are conducting Phase \d+ of.*?\.\s*', '', task,
            flags=re.DOTALL,
        )

        # Use first line only, capped at 200 chars
        first_line = cleaned.split('\n')[0].strip()
        return first_line[:200]

    # ------------------------------------------------------------------
    # Async
    # ------------------------------------------------------------------

    async def run_async(self, task: str, context: Optional[str] = None) -> Dict[str, Any]:
        """Async version of run()."""
        return await asyncio.get_event_loop().run_in_executor(
            None, lambda: self.run(task, context)
        )
