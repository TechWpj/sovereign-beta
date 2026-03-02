from __future__ import annotations

import re
from collections import defaultdict
from typing import Dict, List, Tuple


# ---------------------------------------------------------------------------
# Semantic Intents — natural language descriptions for each cognitive mode.
# When the SemanticTaskClassifier finds cosine similarity > 0.65 between the
# user query and one of these, it forcefully overrides the regex result.
# ---------------------------------------------------------------------------

SEMANTIC_INTENTS: Dict[str, List[str]] = {
    "tool_use": [
        "open an application or program on my computer",
        "launch a website in the browser",
        "play a song or video on YouTube",
        "take a screenshot of my screen",
        "control the system volume or mute audio",
        "read or write a file on disk",
        "kill a running process or task",
        "interact with buttons and UI elements on screen",
        "search the web for current information",
        "install or uninstall software",
        "control system power shutdown restart sleep",
        "click on a button or element on screen",
        "automate browser actions like filling forms",
        "inspect UI elements and accessibility tree",
        "create a Word document or Excel spreadsheet or PDF",
    ],
    "research": [
        "verify a claim with credible sources",
        "fact check this statement",
        "find peer-reviewed evidence or citations",
        "look up reliable references for this topic",
        "research a topic and generate a document or report",
        "carry out research to produce a detailed report",
        "investigate and write a comprehensive document",
        "look into this topic and save findings",
        "deep dive into a subject and document it",
        "gather information and expand knowledge",
    ],
    "analysis": [
        "compare the pros and cons of these options",
        "evaluate and analyze this data critically",
        "review the advantages and disadvantages",
        "assess the implications of this decision",
    ],
    "code": [
        "write a Python script or function",
        "debug this code and fix the error",
        "implement an algorithm in JavaScript",
        "create a program to automate this task",
    ],
    "math": [
        "calculate this mathematical expression",
        "solve this equation or formula",
        "compute statistics or probability",
    ],
    "creative": [
        "write a story or poem",
        "create a fictional narrative",
        "imagine a creative scenario",
        "create generative art or algorithmic art",
        "design a poster or visual artwork",
        "build a website or landing page",
    ],
    "simple": [
        "define this word or concept",
        "explain how something works",
        "answer a basic factual question",
        "hello hi greetings",
    ],
    "memory_recall": [
        "what were we talking about earlier",
        "do you remember what I said before",
        "recall our previous conversation",
        "what did I ask you yesterday",
        "remind me what we discussed",
    ],
    "needs_clarification": [
        "do something with this",
        "help me with that thing",
        "fix it",
        "make it better",
    ],
    "product_info": [
        "what are you and what can you do",
        "who made you or who created this system",
        "tell me about Sovereign Titan or Meredosia Sovereign",
        "what models or tools does this system use",
        "how does this AI system work",
    ],
    "document_creation": [
        "create a Word document or docx file",
        "generate a professional document with formatting",
        "make a spreadsheet or Excel file",
        "create a PDF report or presentation",
        "write a Microsoft Word document about a topic",
    ],
}

# Threshold for semantic intent bypass — if cosine similarity between the
# user query and any intent description exceeds this, the semantic result
# overrides the regex classifier.
SEMANTIC_BYPASS_THRESHOLD = 0.65


class TaskClassifier:
    """Classifies tasks to determine best model.

    Uses weighted pattern matching with negative patterns to avoid
    false-positive routing to tool_use for conversational queries.
    """

    # (pattern, weight) — higher weight = stronger signal for that category.
    # Patterns are matched against the lowercased query.
    TASK_PATTERNS: Dict[str, List[Tuple[str, int]]] = {
        "code": [
            (r'\b(code|program|function|script|debug|implement|api)\b', 1),
            (r'\b(python|javascript|java|c\+\+|typescript|rust|golang)\b', 1),
            (r'\b(algorithm|class|method|variable|syntax|compile|runtime)\b', 1),
            # "write/create/generate me a script/code/function" — strong code signal
            (r'\b(write|create|generate|build|make)\b.+\b(script|code|function|class|program|module)\b', 3),
            (r'\b(script|code|function|class|program)\b.+\b(that|which|to)\b', 2),
        ],
        "math": [
            (r'\b(calculate|compute|solve|equation|formula|math|algebra|calculus)\b', 1),
            (r'\b(derivative|integral|probability|statistics)\b', 1),
            (r'[\d\+\-\*/\=\(\)]{3,}', 1),
        ],
        "creative": [
            (r'\b(write|story|poem|creative|imagine|describe|narrative)\b', 1),
            (r'\b(fiction|character|plot|scene|dialogue)\b', 1),
        ],
        "opinion": [
            (r'\b(?:what do you think|your (?:opinion|thoughts?|view))\b', 3),
            (r'\b(?:how do you feel|do you (?:think|believe|agree))\b', 3),
            (r'\b(?:pros and cons|advantages and disadvantages|implications)\b', 2),
        ],
        "analysis": [
            (r'\b(analyze|analysis|compare|evaluate|assess|review)\b', 1),
            (r'\b(pros|cons|advantages|disadvantages|implications)\b', 1),
        ],
        "simple": [
            # Short factual questions
            (r'^(what|who|when|where|why|how) (is|are|was|were|did|do|does|can|could|should|would) ', 1),
            (r'\b(define|meaning|explain|tell me about|what does)\b', 1),
            (r'^(hi|hello|hey|thanks|thank you|good morning|good night|bye)\b', 2),
        ],
        "medical": [
            (r'\b(health|symptom|diagnosis|medication|treatment|disease|doctor|medical)\b', 1),
            (r'\b(vaccine|surgery|prescription|dosage|therapy|chronic|acute)\b', 1),
        ],
        "legal": [
            (r'\b(contract|legal|lawsuit|attorney|court|liability|clause|agreement)\b', 1),
            (r'\b(jurisdiction|plaintiff|defendant|statute|regulation|compliance)\b', 1),
        ],
        "professional_doc": [
            (r'\b(memo|proposal|resume|cover\s+letter|business\s+plan|executive\s+summary)\b', 1),
            (r'\b(report)\b.+\b(write|draft|create|generate)\b', 2),
            (r'\b(write|draft|create)\b.+\b(memo|report|proposal|resume|cover\s+letter)\b', 2),
        ],
        "email": [
            (r'\b(email|e-mail)\b', 1),
            (r'\b(reply\s+to|draft\s+a|subject\s+line|correspondence)\b', 1),
            (r'\b(write|draft|compose)\b.+\b(email|message|reply)\b', 2),
        ],
        "research": [
            (r'\b(verify|credible|citation|fact[- ]check|peer[- ]reviewed|evidence)\b', 1),
            (r'\b(source|reference)\b.+\b(reliable|credible|check)\b', 2),
            (r'\b(research|investigate)\b.+\b(document|report|paper|write[\s-]*up)\b', 3),
            (r'\b(deep|comprehensive|thorough)\s+research\b', 3),
            (r'\b(look\s+into|find\s+out\s+about|deep\s+dive)\b', 2),
        ],
        "product_info": [
            (r'\b(?:what are you|who (?:made|created|built) you|what can you do)\b', 5),
            (r'\b(?:tell me about|what is)\b.+\b(?:titan|sovereign)\b', 5),
            (r'\b(?:sovereign titan|meredosia)\b', 4),
            (r'\bhow does (?:titan|this system|sovereign) work\b', 4),
        ],
        "document_creation": [
            (r'\b(?:create|write|generate|make|build)\b.+\b(?:word\s*doc|docx|microsoft\s*word)\b', 4),
            (r'\b(?:create|write|generate|make)\b.+\b(?:spreadsheet|excel|xlsx)\b', 4),
            (r'\b(?:create|generate)\b.+\b(?:pdf|powerpoint|pptx|presentation|slides)\b', 4),
            (r'\b(?:word|excel|pdf|docx|xlsx|pptx)\s+(?:document|file|report)\b', 3),
        ],
        "memory_recall": [
            (r'\b(?:what|do you)\b.+\b(?:we|were|was)\b.+\b(?:talking|discussing|said)\b', 3),
            (r'\b(?:remember|recall|remind)\b.+\b(?:earlier|before|yesterday|last\s+time|previous)\b', 3),
            (r'\b(?:what did I|what was I|what were we)\b.+\b(?:ask|say|tell|discuss)\b', 3),
            (r'\b(?:our|my)\s+(?:previous|earlier|last)\s+(?:conversation|chat|discussion)\b', 3),
        ],
        "education": [
            (r'\b(explain|teach|tutor|learn|understand)\b.+\b(how|why|what|concept)\b', 1),
            (r'\b(how\s+does|why\s+does|how\s+do|why\s+do)\b', 1),
        ],
        "technical_writing": [
            (r'\b(documentation|readme|guide|tutorial|how[- ]to)\b', 1),
            (r'\b(write|create|generate)\b.+\b(documentation|api\s+docs|readme|guide)\b', 2),
        ],
        "external_ai": [
            # "ask gemini/claude/chatgpt ..."
            (r'\b(?:ask|use|query|call|consult)\s+(?:gemini|claude|chatgpt|gpt|openai)\b', 5),
            # "have gemini/claude/chatgpt ..."
            (r'\b(?:have|let|get)\s+(?:gemini|claude|chatgpt|gpt|openai)\b', 4),
            # "with gemini/claude/chatgpt"
            (r'\bwith\s+(?:gemini|claude|chatgpt|gpt|openai)\b', 3),
            # "generate image with DALL-E / Imagen"
            (r'\b(?:generate|create|make)\b.+\b(?:image|picture|photo)\b.+\b(?:dall-?e|imagen)\b', 5),
        ],
        "tool_use": [
            # Explicit program/process control verbs with a target (2 words minimum context)
            (r'\b(open|launch|start|run)\b.+\b(app|program|calculator|notepad|chrome|firefox|'
             r'edge|explorer|cmd|powershell|spotify|discord|steam|vlc|obs|blender|'
             r'word|excel|outlook|settings|browser|paint|terminal|vscode|code|'
             r'task\s*manager|taskmgr|snipping\s*tool|teams|zoom|slack|gimp|'
             r'audacity|obs|git|python|node)\b', 2),
            # Bare "open X" / "launch X" — even without a known app name
            (r'^(open|launch|start|run)\s+\w', 2),
            (r'\b(kill|terminate|end|close)\b.+\b(process|task|app|program|window)\b', 2),
            (r'\b(open|go\s*to|visit|navigate)\b.+\b(http|www|\.com|\.org|\.net|website|url)\b', 2),
            # Volume / audio hardware / TTS
            (r'\b(volume|mute|unmute|set volume|speak|say aloud)\b', 2),
            (r'\b(say|speak|read\s+aloud)\b.+\b(out\s+loud|aloud|hello|text|this)\b', 3),
            # Screenshot
            (r'\b(screenshot|screen\s*capture|take a screenshot)\b', 2),
            # Screen interaction — click, scroll, type, drag, keyboard
            (r'\b(click|double[- ]?click|right[- ]?click)\b', 3),
            (r'\b(scroll)\b.+\b(up|down|left|right|page)\b', 3),
            (r'^scroll\b', 3),
            (r'\b(type|enter|input)\b.+\b(text|into|in the|field|box|bar)\b', 2),
            (r'\bpress\b.+\b(ctrl|alt|shift|enter|escape|esc|tab|f\d+|key|button)\b', 3),
            (r'\b(hotkey|keyboard shortcut|key combo|keystroke)\b', 3),
            (r'\b(drag|drop)\b.+\b(to|from|into|onto)\b', 2),
            (r'\b(find|locate)\b.+\b(on\s*screen|button|icon|text|element)\b', 2),
            # Screen observation
            (r"\b(what'?s|what is|show me what'?s)\b.+\b(on\s*(my\s*)?screen|visible|displayed)\b", 3),
            (r'\b(look at|see|check)\b.+\b(screen|display|monitor|desktop)\b', 2),
            # Window management
            (r'\b(minimize|maximize|restore|snap|tile|arrange)\b.+\b(window|app)\b', 3),
            (r'\b(list|show|what)\b.+\b(open\s*)?(windows|apps|programs|processes)\b', 3),
            (r'\b(focus|switch to|bring|activate|foreground)\b.+\b(window|app)\b', 2),
            (r'\b(close|minimize|maximize)\b.+\b(window|tab)\b', 2),
            # Clipboard
            (r'\b(copy|paste|clipboard|cut)\b', 2),
            # Time / date queries (need code_execute or shell)
            (r'\b(what time|current time|what.s the time|tell me the time)\b', 3),
            (r'\b(what.s the date|current date|today.s date|what day)\b', 3),
            # File operations with explicit file/path context
            (r'\b(read|write|delete|create)\b.+\b(file|folder|directory|document)\b', 2),
            # "Write X to <filepath>" — file path signals tool_use
            (r'\b(write|save)\b.+\b(to|into)\b.+[/\\]\w+', 3),
            # Software management
            (r'\b(install|uninstall)\b.+\b(software|package|program|app)\b', 2),
            # Docker / WSL / services
            (r'\b(docker|container|wsl)\b', 1),
            (r'\b(start|stop|restart)\b.+\bservice\b', 2),
            # System power
            (r'\b(shut\s*down|restart|reboot|sleep|lock|hibernate)\b.+\b(computer|system|pc|machine)\b', 2),
            # Fetch / download
            (r'\b(fetch|download|scrape)\b.+\b(page|url|website|content)\b', 2),
            # Play media (with explicit media keyword)
            (r'\b(play|stream)\b.+\b(song|video|music|youtube|spotify)\b', 2),
            # Bare "play X" / "listen to X" — media playback intent
            (r'^(?:play|listen\s+to)\s+\w', 2),
            # Search the web (with explicit intent)
            (r'\b(search|look\s*up|google|bing)\b.+\b(for|about|on)\b', 1),
            # "search for X and open" — always tool_use, never code/analysis
            (r'\b(search|find|look\s*up)\b.+\b(and|then)\s+(open|launch|go\s+to|navigate|visit)\b', 4),
            # Complex web automation tasks (book, order, buy, sign up, fill out, etc.)
            (r'\b(book|reserve|order|purchase|buy)\b.+\b(flight|hotel|ticket|food|pizza|ride|uber|lyft|appointment|restaurant|table)\b', 4),
            (r'\b(fill|fill\s*out|complete|submit)\b.+\b(form|application|survey|registration|signup|sign[- ]?up)\b', 4),
            (r'\b(sign\s*up|register|log\s*in|login|sign\s*in)\b.+\b(for|to|on|at)\b', 3),
            (r'\b(download|save)\b.+\b(pdf|file|image|document|report|spreadsheet)\b', 3),
            (r'\b(list|show|get)\b.+\b(running\s*)?(process|processes|services)\b', 3),
            # System info queries that need tools
            (r'\b(what apps|installed apps|what programs|what software)\b', 2),
            (r'\b(system info|hardware|cpu usage|ram usage|disk space|gpu)\b', 1),
            # "What GPU/CPU/RAM do I have" — strong hardware query signal
            (r'\b(what|which|my)\b.+\b(gpu|cpu|ram|processor|graphics\s*card|video\s*card)\b', 3),
            # Process / memory usage queries
            (r'\b(top|most).*(process|memory|cpu|ram)\b', 3),
            (r'\b(process|app|program)s?.*(using|consuming|taking).*(memory|cpu|ram)\b', 3),
            (r'\b(memory|cpu|ram).*(usage|hog)\b', 2),
            (r'\b(what|which).*(process|app|program)s?.*(running|active)\b', 2),
        ],
    }

    # Negative patterns — if these match, REDUCE tool_use score.
    # Prevents conversational uses of "open", "run", "start", etc.
    _NEGATIVE_TOOL_PATTERNS: List[Tuple[str, int]] = [
        # Questions about concepts, not commands — but NOT time/date/screen queries
        (r'^(who|when|where|why|how|can|could|should|would|is|are|do|does)\b', 1),
        # "what" questions — only penalize if NOT asking about screen/time/date/system/hardware
        (r'^what\b(?!.*(time|date|day|screen|visible|displayed|open|running|installed|apps|on my|gpu|cpu|ram|hardware|windows|process))', 1),
        # Explicit negation
        (r"\b(don'?t|do not|never|can'?t|cannot|shouldn'?t|won'?t)\b", 2),
        # Asking about capabilities / opinions / explanations
        (r'\b(explain|describe|what do you think|your opinion)\b', 1),
        # "write/create a script/code/function" — this is a coding task, not tool_use
        (r'\b(write|create|generate|build|make)\b.+\b(script|code|function|class|program|module)\b', 3),
    ]

    @classmethod
    def classify(cls, query: str) -> str:
        """Classify a query into task type."""
        query_lower = query.lower().strip()

        scores: Dict[str, float] = defaultdict(float)

        for task_type, patterns in cls.TASK_PATTERNS.items():
            for pattern, weight in patterns:
                if re.search(pattern, query_lower):
                    scores[task_type] += weight

        # Apply negative patterns to reduce tool_use false positives
        if scores.get("tool_use", 0) > 0:
            for pattern, penalty in cls._NEGATIVE_TOOL_PATTERNS:
                if re.search(pattern, query_lower):
                    scores["tool_use"] -= penalty
            # Floor at 0
            if scores["tool_use"] <= 0:
                del scores["tool_use"]

        if not scores:
            return "general"

        return max(scores, key=scores.get)  # type: ignore[arg-type]
