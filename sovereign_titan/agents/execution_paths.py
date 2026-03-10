"""Execution Path Router — deterministic multi-step workflow engine.

Instead of trusting a 3B model to follow multi-step plans via
THOUGHT→ACTION→OBSERVATION loops, this module defines named execution
paths (templates) and executes them step-by-step in code.

The model's role is reduced to:
  1. Parameter extraction (what app? what query? what URL?)
  2. Result parsing (extract URL from search results)

Flow control is handled deterministically by Python.

Each path records its outcome so future routing decisions improve over time.
"""
from __future__ import annotations

import json
import logging
import os
import re
import time
from dataclasses import dataclass, field
from typing import (
    TYPE_CHECKING, Any, Callable, Dict, List, Optional, Tuple,
    Generator,
)

if TYPE_CHECKING:
    from sovereign_titan.tools.registry import ToolRegistry
    from sovereign_titan.models.nexus import ModelNexus

from sovereign_titan.agents.step_graph import StepGraph, StepNode, StepOrderError

logger = logging.getLogger("ExecutionPaths")


# ---------------------------------------------------------------------------
# URL extraction helpers
# ---------------------------------------------------------------------------

_URL_RE = re.compile(r'https?://[^\s<>"\')\]]+')

# Math expressions should NOT be routed to search_only
_MATH_RE = re.compile(
    r'\d\s*[\+\-\*\/\^%]\s*\d|'                # "1547 * 382"
    r'\b(?:calculate|compute|solve|math|equation|factorial|remainder)\b|'
    r'\b(?:square\s+root|cube\s+root|percent\s+of|divided\s+by)\b|'
    r'\b(?:multiply|add|subtract|divide)\b.*\b\d|'     # "multiply 5 by 3"
    r'\b\d+\s*(?:plus|minus|times|over|mod)\s*\d|'     # "5 plus 3"
    r'\bsqrt\b|\bsin\b|\bcos\b|\blog\b|\btan\b|\bexp\b',  # math functions
    re.IGNORECASE,
)

# Queries that look like "what is X" but should NOT go to search_only
# because they need a specific tool (clipboard, volume, calculator, etc.)
# create_document should NOT fire when the task is primarily about research
_CREATE_DOC_EXCLUSION_RE = re.compile(
    r'\b(?:research|investigate|analyze|study|explore|find\s+out|look\s+into)\b',
    re.IGNORECASE,
)

# Detect when a create_document task requires model-generated content
# (e.g. "write a 1000 word document on climate change")
_DOC_NEEDS_CONTENT_RE = re.compile(
    r'\b(\d+)\s*(?:word|page|paragraph)',
    re.IGNORECASE,
)
_DOC_WRITE_ABOUT_RE = re.compile(
    r'\b(?:write|draft|generate|create)\b.*\b(?:about|on|regarding)\b',
    re.IGNORECASE,
)

_SEARCH_ONLY_EXCLUSION_RE = re.compile(
    r'\b(?:clipboard|copy|paste|volume|mute|unmute|screenshot|screen\s*capture)\b|'
    r'\b(?:calculator|calculate|compute|solve|factorial|square\s+root)\b|'
    r'\b(?:ask\s+(?:gemini|claude|chatgpt|gpt))\b|'
    r'\b(?:claude\s+code)\b|'
    r'\b(?:open|launch|start|run)\s+\w|'          # app launch
    r'\b(?:play|listen\s+to)\s+\w|'               # music playback
    r'\b(?:time|date|clock)\b.*\b(?:is it|right now|currently)\b|'
    r'\b(?:what|which)\b.*\b(?:process|app|program)s?\b.*\b(?:running|active|using)\b',
    re.IGNORECASE,
)


def extract_first_url(text: str) -> Optional[str]:
    """Pull the first HTTP(S) URL out of text."""
    m = _URL_RE.search(text)
    return m.group(0).rstrip(".,;:") if m else None


def extract_best_url(text: str, keyword: str = "") -> Optional[str]:
    """Extract the best URL from search results, preferring keyword match.

    For YouTube queries, strongly prefers watch?v= URLs over search/music pages.
    """
    urls = _URL_RE.findall(text)
    if not urls:
        return None

    # Clean trailing punctuation
    urls = [u.rstrip(".,;:") for u in urls]

    if not keyword:
        return urls[0]

    keyword_lower = keyword.lower()

    # Detect if this is a YouTube/media query (keyword contains music terms
    # or site:youtube.com was in the search)
    _is_youtube_query = any(
        w in keyword_lower for w in ("youtube", "song", "music", "video", "audio")
    )

    # Score each URL — higher is better
    def _score(url: str) -> int:
        s = 0
        url_lower = url.lower()
        # Direct YouTube video link is the gold standard
        if "youtube.com/watch?v=" in url_lower or "youtu.be/" in url_lower:
            s += 100
        # YouTube Music search pages are low quality
        elif "music.youtube.com/search" in url_lower:
            s -= 50
        # YouTube channel/user/playlist pages — not a specific video
        elif re.search(r'youtube\.com/(?:channel|user|playlist|@)', url_lower):
            s -= 40
        # Massive penalty for non-YouTube domains on YouTube queries.
        # Prevents hallucinated links to MP3XD, SoundCloud, etc.
        elif _is_youtube_query and "youtube.com" not in url_lower and "youtu.be" not in url_lower:
            s -= 500
        # Generic search pages are low quality
        if "/search" in url_lower and "watch" not in url_lower:
            s -= 30
        # Wikipedia is informational, not media playback
        if "wikipedia.org" in url_lower:
            s -= 20
        # Prefer URLs in context that mentions the keyword
        idx = text.find(url)
        if idx >= 0:
            context = text[max(0, idx - 200):idx + len(url) + 200].lower()
            if keyword_lower in context:
                s += 50
        return s

    best = max(urls, key=_score)
    return best


# ---------------------------------------------------------------------------
# Execution Step
# ---------------------------------------------------------------------------

@dataclass
class ExecutionStep:
    """A single step in an execution path.

    Attributes:
        tool: Tool name to call (e.g., "web_search", "system_control")
        build_params: Callable that takes (task, extracted_vars, prev_result)
            and returns the tool kwargs dict.
        extract: Optional callable that takes the tool result and returns
            a dict of extracted variables to pass to the next step.
        description: Human-readable description of what this step does.
        delay: Seconds to wait after this step (for UI to settle).
        provides: Variable names this step's extract() produces.
        needs: Variable names this step's build_params() requires.
        condition: Optional callable — skip this step if it returns False.
        on_fail: Failure policy: "abort" (default), "skip", or "retry".
        max_retries: Number of retries when on_fail is "retry".
    """
    tool: str
    build_params: Callable[..., Dict[str, Any]]
    extract: Optional[Callable[..., Dict[str, str]]] = None
    description: str = ""
    delay: float = 0.0
    provides: set = field(default_factory=set)
    needs: set = field(default_factory=set)
    condition: Optional[Callable[[Dict], bool]] = None
    on_fail: str = "abort"
    max_retries: int = 0


# ---------------------------------------------------------------------------
# Execution Path
# ---------------------------------------------------------------------------

@dataclass
class ExecutionPath:
    """A named workflow template with ordered steps.

    Attributes:
        name: Unique path identifier (e.g., "search_and_open_url")
        pattern: Compiled regex that matches user intents for this path.
        steps: Ordered list of ExecutionStep objects.
        description: Human-readable description.
        extract_params: Callable that takes the raw user task string and
            returns a dict of extracted parameters (e.g., {"query": "..."}).
        priority: Higher priority paths are checked first (default 50).
        semantic_intents: Natural-language descriptions that the Semantic
            Router can match against (cosine similarity).  When the Brain
            Stem matches one of these, this path is triggered even if the
            regex doesn't match.
    """
    name: str
    pattern: re.Pattern
    steps: List[ExecutionStep]
    description: str = ""
    extract_params: Optional[Callable[[str], Dict[str, str]]] = None
    priority: int = 50
    semantic_intents: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Path Outcome Record
# ---------------------------------------------------------------------------

@dataclass
class PathOutcome:
    """Tracks success/failure rates for an execution path."""
    path_name: str
    success_count: int = 0
    fail_count: int = 0
    last_used: float = 0.0
    last_error: str = ""

    @property
    def total(self) -> int:
        return self.success_count + self.fail_count

    @property
    def success_rate(self) -> float:
        if self.total == 0:
            return 0.5  # Prior: assume 50% for untried
        return self.success_count / self.total

    def to_dict(self) -> Dict[str, Any]:
        return {
            "path_name": self.path_name,
            "success_count": self.success_count,
            "fail_count": self.fail_count,
            "last_used": self.last_used,
            "last_error": self.last_error,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> PathOutcome:
        return cls(
            path_name=d["path_name"],
            success_count=d.get("success_count", 0),
            fail_count=d.get("fail_count", 0),
            last_used=d.get("last_used", 0.0),
            last_error=d.get("last_error", ""),
        )


# ---------------------------------------------------------------------------
# Built-in parameter extractors
# ---------------------------------------------------------------------------

def _extract_search_query(task: str) -> Dict[str, str]:
    """Extract a web search query from the user's task."""
    # Remove common prefixes
    cleaned = re.sub(
        r'^(?:please\s+)?(?:search\s+(?:for|the\s+web\s+for)\s+|'
        r'find\s+(?:me\s+)?(?:the\s+)?|'
        r'look\s+up\s+|google\s+)',
        '', task, flags=re.IGNORECASE,
    ).strip().rstrip('.')
    return {"query": cleaned or task}


def _extract_search_and_open(task: str) -> Dict[str, str]:
    """Extract query and browser hint from 'find X and open it' tasks."""
    # Patterns like "find the URL for X on YouTube and open Chrome to it"
    # or "search for X and open the link"
    query_match = re.search(
        r'(?:find|search\s+for|look\s+up)\s+(?:the\s+)?(?:url\s+for\s+)?'
        r'(.+?)\s+(?:and|then)\s+(?:open|launch|start)',
        task, re.IGNORECASE,
    )
    if query_match:
        query = query_match.group(1).strip()
    else:
        # Fallback: strip the "and open..." part
        query = re.sub(
            r'\s+(?:and|then)\s+(?:open|launch).*$', '', task, flags=re.IGNORECASE
        ).strip()
        query = re.sub(
            r'^(?:please\s+)?(?:find|search\s+for|look\s+up)\s+',
            '', query, flags=re.IGNORECASE,
        ).strip()
    return {"query": query or task, "browser": "chrome"}


def _extract_play_media(task: str) -> Dict[str, str]:
    """Extract media query from 'play X on YouTube' tasks."""
    # "play Cradles by Sub Urban on YouTube"
    # "open YouTube and play Cradles by Sub Urban"
    # "play imported by black"
    # "play despacito"
    play_match = re.search(
        r'(?:play|watch|listen\s+to)\s+(?:(?:a|the|some|this|that|my)\s+)?'
        r'(?:(?:song|video|music|track)\s+)?'
        r'(.+?)(?:\s+on\s+(?:youtube|spotify|chrome|browser))?$',
        task, re.IGNORECASE,
    )
    if play_match:
        media = play_match.group(1).strip()
    else:
        media = task

    # Clean up trailing "on YouTube" etc.
    media = re.sub(
        r'\s+on\s+(?:youtube|spotify|chrome|the\s+browser)$', '',
        media, flags=re.IGNORECASE,
    )
    # Clean up leading "open Chrome/YouTube and" etc.
    media = re.sub(
        r'^(?:open\s+)?(?:chrome|youtube|browser)\s+(?:and|to)\s+(?:play|watch)\s+',
        '', media, flags=re.IGNORECASE,
    )
    # Strip filler words that crept in from the regex
    media = re.sub(r'^(?:called|named|titled)\s+', '', media, flags=re.IGNORECASE)

    # Try YouTube Data API v3 first — returns exact video IDs, much more
    # reliable than web-searching "site:youtube.com".
    try:
        from sovereign_titan.sources.clients import search_youtube
        yt_results = search_youtube(media, limit=3)
        if yt_results and yt_results[0].get("url"):
            return {
                "query": media,
                "media_name": media,
                "browser": "chrome",
                "found_url": yt_results[0]["url"],
            }
    except Exception:
        pass

    # Fallback: web search with site:youtube.com
    query = f"{media} site:youtube.com"

    return {"query": query, "media_name": media, "browser": "chrome"}


def _extract_open_website(task: str) -> Dict[str, str]:
    """Extract website from 'open YouTube' or 'go to google.com'."""
    # Known site mappings
    _SITE_URLS = {
        "youtube": "https://www.youtube.com",
        "google": "https://www.google.com",
        "gmail": "https://mail.google.com",
        "reddit": "https://www.reddit.com",
        "twitter": "https://twitter.com",
        "x": "https://twitter.com",
        "github": "https://github.com",
        "facebook": "https://www.facebook.com",
        "instagram": "https://www.instagram.com",
        "twitch": "https://www.twitch.tv",
        "amazon": "https://www.amazon.com",
        "netflix": "https://www.netflix.com",
        "spotify": "https://open.spotify.com",
        "wikipedia": "https://www.wikipedia.org",
        "linkedin": "https://www.linkedin.com",
        "discord": "https://discord.com/app",
        "stackoverflow": "https://stackoverflow.com",
        "stack overflow": "https://stackoverflow.com",
    }

    task_lower = task.lower()

    # Check for explicit URL in task
    url_match = _URL_RE.search(task)
    if url_match:
        return {"url": url_match.group(0), "browser": "chrome"}

    # Check known sites
    for site_name, url in _SITE_URLS.items():
        if site_name in task_lower:
            return {"url": url, "site_name": site_name, "browser": "chrome"}

    # Try to extract domain
    domain_match = re.search(r'(\w+\.(?:com|org|net|io|dev|tv|co))', task_lower)
    if domain_match:
        return {"url": f"https://{domain_match.group(1)}", "browser": "chrome"}

    return {"url": "https://www.google.com", "browser": "chrome"}


def _extract_app_launch(task: str) -> Dict[str, str]:
    """Extract app name from 'open/launch X'."""
    match = re.match(
        r'^(?:please\s+)?(?:open|launch|start|run)\s+(.+?)\.?\s*$',
        task.strip(), re.IGNORECASE,
    )
    if match:
        return {"app_name": match.group(1).strip()}
    return {"app_name": task}


def _extract_kill_process(task: str) -> Dict[str, str]:
    """Extract process name from kill/stop/close commands."""
    match = re.search(
        r'(?:kill|stop|close|end|terminate)\s+(?:the\s+)?(.+?)(?:\s+process)?\s*$',
        task.strip(), re.IGNORECASE,
    )
    if match:
        return {"target": match.group(1).strip()}
    return {"target": task}


def _extract_system_info(task: str) -> Dict[str, str]:
    """Extract system info query type.

    Maps user-facing terms to valid system_map query_types:
    summary, displays, monitors, audio, cameras, usb, bluetooth,
    printers, network, processes, services, startup, motherboard,
    bios, disks, firewall, antivirus, docker, wsl, software, storage.
    """
    task_lower = task.lower()
    # GPU/graphics → motherboard (contains GPU info) or summary
    if any(w in task_lower for w in ("gpu", "graphics", "video card")):
        return {"query_type": "summary"}
    if any(w in task_lower for w in ("cpu", "processor")):
        return {"query_type": "summary"}
    if any(w in task_lower for w in ("ram", "memory")):
        return {"query_type": "summary"}
    if any(w in task_lower for w in ("disk", "storage", "drive", "ssd", "hdd")):
        return {"query_type": "disks"}
    if any(w in task_lower for w in ("network", "ip", "wifi", "ethernet")):
        return {"query_type": "network"}
    if any(w in task_lower for w in ("display", "monitor", "screen")):
        return {"query_type": "displays"}
    if any(w in task_lower for w in ("audio", "speaker", "microphone", "sound")):
        return {"query_type": "audio"}
    if any(w in task_lower for w in ("bluetooth",)):
        return {"query_type": "bluetooth"}
    if any(w in task_lower for w in ("printer",)):
        return {"query_type": "printers"}
    if any(w in task_lower for w in ("process", "running")):
        return {"query_type": "processes"}
    return {"query_type": "summary"}


def _extract_volume_control(task: str) -> Dict[str, str]:
    """Extract volume action and level."""
    task_lower = task.lower()
    if "mute" in task_lower:
        return {"action": "mute"}
    if "unmute" in task_lower:
        return {"action": "unmute"}
    vol_match = re.search(r'(?:volume|vol)\s*(?:to|at)?\s*(\d+)', task_lower)
    if vol_match:
        return {"action": "set_volume", "level": vol_match.group(1)}
    if any(w in task_lower for w in ("louder", "up", "increase", "raise")):
        return {"action": "volume_up"}
    if any(w in task_lower for w in ("quieter", "down", "decrease", "lower")):
        return {"action": "volume_down"}
    return {"action": "set_volume", "level": "50"}


def _extract_read_file(task: str) -> Dict[str, str]:
    """Extract file path from read/show commands."""
    # Try to find a file path (with extension)
    path_match = re.search(r'(?:read|show|display|open|cat)\s+(?:the\s+)?(?:file\s+)?([^\s]+\.\w+)', task, re.IGNORECASE)
    if path_match:
        return {"path": path_match.group(1)}
    # Fallback: everything after the verb
    match = re.search(r'(?:read|show|display|cat)\s+(?:the\s+)?(?:file\s+)?(.+?)\.?\s*$', task, re.IGNORECASE)
    if match:
        return {"path": match.group(1).strip()}
    return {"path": ""}


def _extract_write_file(task: str) -> Dict[str, str]:
    """Extract file path and content from write/save commands."""
    # Pattern 1: "write <content> to <path>"
    match = re.search(
        r'(?:write|save)\s+(.+?)\s+(?:to|into)\s+([^\s]+(?:[/\\][^\s]+|\.\w+))',
        task, re.IGNORECASE,
    )
    if match:
        content = match.group(1).strip()
        path = match.group(2).strip()
        # Strip leading filler words from content
        content = re.sub(r'^(?:this\s+)?(?:text\s+)?', '', content, flags=re.IGNORECASE).strip()
        return {"path": path, "content": content}
    # Pattern 2: "save to file.txt: content" or "write to file.txt: content"
    match = re.search(
        r'(?:write|save)\s+(?:this\s+)?(?:to|into)\s+([^\s:]+)(?::\s*(.+))?$',
        task, re.IGNORECASE,
    )
    if match:
        path = match.group(1).strip()
        content = (match.group(2) or "").strip()
        return {"path": path, "content": content}
    return {"path": "", "content": ""}


def _extract_run_python(task: str) -> Dict[str, str]:
    """Extract Python code from execution commands."""
    # Look for code blocks
    code_match = re.search(r'```(?:python)?\s*\n?(.*?)```', task, re.DOTALL)
    if code_match:
        return {"code": code_match.group(1).strip()}
    # "run this code: ..."
    code_match = re.search(r'(?:run|execute)\s+(?:this\s+)?(?:python\s+)?(?:code)?:?\s*(.+)$', task, re.IGNORECASE | re.DOTALL)
    if code_match:
        return {"code": code_match.group(1).strip()}
    return {"code": ""}


def _extract_install_software(task: str) -> Dict[str, str]:
    """Extract software name from install commands."""
    raw = task.strip()
    match = re.search(
        r'(?:install|setup|get)\s+(.+?)\.?\s*$',
        raw, re.IGNORECASE,
    )
    if match:
        software = match.group(1).strip()
        # Strip filler words: "the", "a", "package", "program", "app",
        # and trailing qualifiers like "with pip", "using npm", "via chocolatey"
        software = re.sub(
            r'\b(?:with|using|via|from|through)\s+\S+$', '', software, flags=re.IGNORECASE,
        ).strip()
        software = re.sub(
            r'\b(?:the|a|an)\s+', '', software, flags=re.IGNORECASE,
        ).strip()
        software = re.sub(
            r'\s+(?:package|program|app|application|software|library|module)$',
            '', software, flags=re.IGNORECASE,
        ).strip()
        return {"software": software}
    return {"software": raw}


def _extract_speak_text(task: str) -> Dict[str, str]:
    """Extract text to speak from say/speak commands.

    Only matches when say/speak is the imperative verb at the start of the
    sentence (with optional polite prefix).  Does NOT match conversational
    uses like "what did you say" or "I'd say that's cool".
    """
    match = re.search(
        r'^(?:please\s+|can\s+you\s+|could\s+you\s+)?'
        r'(?:say|speak|read\s+aloud|tell\s+me)\s+(.+?)\.?\s*$',
        task.strip(), re.IGNORECASE,
    )
    if match:
        return {"text": match.group(1).strip()}
    return {"text": task}


def _extract_focus_window(task: str) -> Dict[str, str]:
    """Extract window name from focus/switch commands."""
    # First try: match with explicit "window" suffix to anchor the capture
    match = re.search(
        r'(?:switch\s+to|focus|activate|bring\s+up)\s+(?:the\s+)?(.+?)\s+window\s*$',
        task.strip(), re.IGNORECASE,
    )
    if match:
        return {"window": match.group(1).strip()}
    # Fallback: no "window" suffix — capture everything after the verb
    match = re.search(
        r'(?:switch\s+to|focus|activate|bring\s+up)\s+(?:the\s+)?(.+?)\s*$',
        task.strip(), re.IGNORECASE,
    )
    if match:
        return {"window": match.group(1).strip()}
    return {"window": task}


def _extract_claude_code_task(task: str) -> Dict[str, str]:
    """Extract the coding prompt from a Claude Code delegation request."""
    cleaned = re.sub(
        r'^(?:please\s+)?(?:ask|have|get|let|use|tell)\s+'
        r'(?:claude\s+)?(?:code\s+)?(?:cli\s+)?(?:to\s+)?',
        '', task, flags=re.IGNORECASE,
    ).strip()
    return {"prompt": cleaned or task}


def _build_claude_code_params(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    return {"prompt": variables.get("prompt", task), "mode": "propose"}


# ---------------------------------------------------------------------------
# Built-in step builders
# ---------------------------------------------------------------------------

def _build_web_search_params(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    return {"query": variables.get("query", task)}


def _build_open_url_in_chrome(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    url = variables.get("found_url") or variables.get("url", "")
    browser = variables.get("browser", "chrome")
    return {"action": "start_program", "target": f"{browser} {url}"}


def _build_open_website(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    url = variables.get("url", "https://www.google.com")
    browser = variables.get("browser", "chrome")
    return {"action": "start_program", "target": f"{browser} {url}"}


def _build_launch_app(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    return {"action": "start_program", "target": variables.get("app_name", "")}


def _extract_url_from_search(result: Any) -> Dict[str, str]:
    """Extract the best URL from a web_search result."""
    text = str(result.output if hasattr(result, "output") else result)
    url = extract_first_url(text)
    return {"found_url": url or ""}


def _extract_url_from_search_with_keyword(
    result: Any, variables: Dict[str, str],
) -> Dict[str, str]:
    """Extract URL from search results, preferring keyword match.

    Only accepts **direct** YouTube video links (watch?v= / youtu.be/).
    Anything else (channel pages, search pages, non-YouTube links) is
    discarded in favour of a YouTube search URL — YouTube's own search
    handles typos, fuzzy matching, and song discovery far better than
    DuckDuckGo or Google with ``site:youtube.com``.
    """
    text = str(result.output if hasattr(result, "output") else result)
    keyword = variables.get("media_name", variables.get("query", ""))
    url = extract_best_url(text, keyword)

    # Accept ONLY direct YouTube video links — these auto-play reliably.
    if url:
        url_lower = url.lower()
        if "youtube.com/watch?v=" in url_lower or "youtu.be/" in url_lower:
            logger.info("Direct YouTube video found for '%s': %s", keyword, url)
            return {"found_url": url}

    # Everything else → YouTube search page.  This is more reliable than
    # opening a wrong video: YouTube auto-corrects typos, ranks by
    # relevance, and the user just clicks the first result.
    from urllib.parse import quote_plus
    safe_keyword = variables.get("media_name", keyword)
    fallback = f"https://www.youtube.com/results?search_query={quote_plus(safe_keyword)}"
    logger.info(
        "YouTube search fallback for '%s' → %s", safe_keyword, fallback,
    )
    return {"found_url": fallback}


def _build_kill_process_params(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    return {"action": "kill_process", "target": variables.get("target", "")}


def _build_system_info_params(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    return {"query_type": variables.get("query_type", "general")}


def _build_volume_control_params(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    action = variables.get("action", "set_volume")
    params: Dict[str, Any] = {"action": action}
    if "level" in variables:
        params["value"] = variables["level"]
    return params


def _build_screenshot_params(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    return {"action": "look"}


def _build_file_read_params(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    return {"path": variables.get("path", "")}


def _build_file_write_params(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    return {"path": variables.get("path", ""), "content": variables.get("content", "")}


def _build_code_execute_params(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    return {"code": variables.get("code", "")}


def _extract_document_create(task: str) -> Dict[str, str]:
    """Extract document type, path, and title from create/write/draft commands."""
    task_lower = task.lower()

    # Determine document type
    if any(w in task_lower for w in ("excel", "spreadsheet", "xlsx")):
        action = "excel"
        ext = ".xlsx"
    elif any(w in task_lower for w in ("pdf",)):
        action = "pdf"
        ext = ".pdf"
    else:
        action = "word"
        ext = ".docx"

    # Try to extract a title / subject
    title_match = re.search(
        r'(?:about|on|regarding|titled?|called|named)\s+(.+?)(?:\s+(?:in|as|to)\s+|\s*$)',
        task, re.IGNORECASE,
    )
    title = title_match.group(1).strip().rstrip('.') if title_match else ""

    # Try to extract output path
    path_match = re.search(
        r'(?:to|as|save\s+(?:to|as)|output\s+to)\s+([^\s]+' + re.escape(ext) + r')',
        task, re.IGNORECASE,
    )
    path = path_match.group(1) if path_match else ""

    return {"action": action, "title": title, "path": path, "ext": ext}


def _build_document_create_params(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    action = variables.get("action", "word")
    title = variables.get("title", "")
    path = variables.get("path", "")
    # Content comes from previous step (research results) or the task itself
    content = ""
    if prev_result:
        content = str(prev_result.output if hasattr(prev_result, "output") else prev_result)
    if not content:
        content = variables.get("content", title or task)
    return {"action": action, "path": path, "title": title, "content": content}


def _build_install_software_params(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    return {"action": "install", "package": variables.get("software", "")}


def _build_speak_params(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    return {"action": "speak", "value": variables.get("text", "")}


def _build_list_windows_params(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    return {"action": "list"}


def _build_focus_window_params(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    return {"action": "focus", "title": variables.get("window", "")}


# ---------------------------------------------------------------------------
# Tool Decision Tree
# ---------------------------------------------------------------------------

class ToolDecisionTree:
    """Deterministic decision tree for mapping tasks to tool calls.

    Replaces the ad-hoc regex rules in ``ReActAgent._auto_correct_tool()``
    with a testable, standalone classifier.  The tree first classifies the
    task into an *action_type*, then extracts the correct (tool_name, params)
    for that action type.
    """

    # Action classification patterns -- checked in order
    _ACTION_PATTERNS: List[Tuple[str, re.Pattern]] = [
        ("kill_process", re.compile(
            r'\b(?:kill|stop|close|terminate)\b.*\b(?:process|program|app)',
            re.IGNORECASE)),
        ("open_url", re.compile(
            r'\b(?:open|go\s+to|visit|navigate)\b.*(?:https?://|\.\w{2,3}\b)',
            re.IGNORECASE)),
        ("open_app", re.compile(
            r'^(?:please\s+)?(?:open|launch|start|run)\s+(?!.*(?:https?://|\.\w{2,3}\b))',
            re.IGNORECASE)),
        ("search", re.compile(
            r'\b(?:search|find|look\s+up|google)\b',
            re.IGNORECASE)),
        ("screenshot", re.compile(
            r'\b(?:screenshot|screen\s*cap|capture\s+(?:the\s+)?screen)\b',
            re.IGNORECASE)),
        ("volume", re.compile(
            r'\b(?:volume|mute|unmute|louder|quieter)\b',
            re.IGNORECASE)),
        ("time_query", re.compile(
            r'\b(?:what\s+time|current\s+time|what.s\s+the\s+time|what\s+date|current\s+date)\b',
            re.IGNORECASE)),
        ("system_info", re.compile(
            r'\b(?:what|show|check)\b.*\b(?:gpu|cpu|ram|memory|disk|hardware|specs?)\b',
            re.IGNORECASE)),
        ("file_read", re.compile(
            r'\b(?:read|show|cat|view)\s+(?:the\s+)?(?:file\s+)?[^\s]+\.\w+',
            re.IGNORECASE)),
        ("file_write", re.compile(
            r'\b(?:write|save)\s+.*\b(?:to|into)\s+[^\s]+\.\w+',
            re.IGNORECASE)),
        ("run_code", re.compile(
            r'\b(?:run|execute)\s+(?:this\s+)?(?:python\s+)?code\b|```python',
            re.IGNORECASE)),
        ("install", re.compile(
            r'\b(?:install|setup)\s+\w+',
            re.IGNORECASE)),
        ("speak", re.compile(
            r'^(?:please\s+|can\s+you\s+|could\s+you\s+)?(?:say|speak|read\s+aloud)\s+',
            re.IGNORECASE)),
        ("list_windows", re.compile(
            r'\b(?:what|list|show)\b.*\b(?:windows?|apps?)\b.*\b(?:open|running|active)\b',
            re.IGNORECASE)),
        ("focus_window", re.compile(
            r'\b(?:switch\s+to|focus|activate)\s+',
            re.IGNORECASE)),
    ]

    # Maps action_type -> (tool_name, param_extractor)
    _TOOL_MAP: Dict[str, Tuple[str, Callable[[str], Dict[str, Any]]]] = {}

    def __init__(self) -> None:
        self._TOOL_MAP = {
            "kill_process": ("system_control", lambda t: {"action": "kill_process", "target": _extract_kill_process(t).get("target", "")}),
            "open_url": ("system_control", lambda t: {"action": "start_program", "target": f"chrome {_extract_open_website(t).get('url', '')}"}),
            "open_app": ("system_control", lambda t: {"action": "start_program", "target": _extract_app_launch(t).get("app_name", "")}),
            "search": ("web_search", lambda t: {"query": _extract_search_query(t).get("query", t)}),
            "screenshot": ("screen_interact", lambda t: {"action": "look"}),
            "volume": ("audio_control", lambda t: _build_volume_control_params(t, _extract_volume_control(t))),
            "time_query": ("clock", lambda t: {}),
            "system_info": ("system_map", lambda t: {"query_type": _extract_system_info(t).get("query_type", "general")}),
            "file_read": ("file_read", lambda t: {"path": _extract_read_file(t).get("path", "")}),
            "file_write": ("file_write", lambda t: _extract_write_file(t)),
            "run_code": ("code_execute", lambda t: {"code": _extract_run_python(t).get("code", "")}),
            "install": ("software_control", lambda t: {"action": "install", "package": _extract_install_software(t).get("software", "")}),
            "speak": ("audio_control", lambda t: {"action": "speak", "value": _extract_speak_text(t).get("text", "")}),
            "list_windows": ("window_control", lambda t: {"action": "list"}),
            "focus_window": ("window_control", lambda t: {"action": "focus", "title": _extract_focus_window(t).get("window", "")}),
        }

    def classify_action(self, task: str) -> Optional[str]:
        """Classify a task into an action type.

        Returns the action_type string or None if no pattern matches.
        """
        for action_type, pattern in self._ACTION_PATTERNS:
            if pattern.search(task):
                return action_type
        return None

    def resolve(self, task: str) -> Optional[Tuple[str, Dict[str, Any]]]:
        """Resolve a task to a (tool_name, tool_params) tuple.

        Returns None if the task cannot be classified.
        """
        action_type = self.classify_action(task)
        if action_type is None:
            return None

        tool_name, param_fn = self._TOOL_MAP[action_type]
        try:
            params = param_fn(task)
        except Exception:
            return None
        return (tool_name, params)


# ---------------------------------------------------------------------------
# Execution Path Router
# ---------------------------------------------------------------------------

class ExecutionPathRouter:
    """Routes user tasks to deterministic execution paths.

    When a path matches, it executes the workflow step-by-step without
    involving the LLM for flow control. Records outcomes for learning.

    Supports optional semantic intent matching via a SemanticToolMatcher —
    paths with ``semantic_intents`` can be triggered by cosine similarity
    even when the regex doesn't fire.
    """

    OUTCOMES_FILE = "path_outcomes.json"

    def __init__(
        self,
        tool_registry: ToolRegistry,
        model_nexus: Optional[ModelNexus] = None,
        app_discovery: Any = None,
        persist_dir: str = ".",
    ):
        self.tools = tool_registry
        self.model = model_nexus
        self.app_discovery = app_discovery
        self.persist_dir = persist_dir
        self.paths: List[ExecutionPath] = []
        self.outcomes: Dict[str, PathOutcome] = {}
        self._semantic_model = None  # Set via set_semantic_model()
        self._intent_cache: Dict[str, Any] = {}  # path_name -> list of embeddings
        self._skill_registry = None  # Set via entry.py wiring
        self._tool_memory = None  # Set via entry.py wiring (ToolOutcomeMemory)
        self._load_outcomes()
        self._register_default_paths()

    def set_semantic_model(self, model: Any) -> None:
        """Set the sentence-transformer model for semantic intent matching.

        Called during wiring (entry.py) after the embedding model is loaded.
        Pre-computes embeddings for all path semantic_intents.
        """
        self._semantic_model = model
        self._intent_cache.clear()
        for path in self.paths:
            if path.semantic_intents:
                try:
                    from sovereign_titan.routing.embedding_pool import encode
                    embs = encode(path.semantic_intents, model=model)
                    self._intent_cache[path.name] = embs
                except Exception:
                    pass
        if self._intent_cache:
            logger.info(
                "Pre-computed semantic intents for %d execution paths",
                len(self._intent_cache),
            )

    def _semantic_match_path(self, task: str, path: ExecutionPath) -> bool:
        """Check if the task matches any of the path's semantic intents.

        Returns True if cosine similarity > 0.65 for any intent.
        """
        if not self._semantic_model or path.name not in self._intent_cache:
            return False
        try:
            from sentence_transformers import util as st_util
            from sovereign_titan.routing.embedding_pool import encode
            query_emb = encode(task, model=self._semantic_model)
            for intent_emb in self._intent_cache[path.name]:
                sim = float(st_util.cos_sim(query_emb, intent_emb)[0][0])
                if sim > 0.65:
                    logger.debug(
                        "Semantic intent match for path '%s' (sim=%.3f): %s",
                        path.name, sim, task[:60],
                    )
                    return True
        except Exception:
            pass
        return False

    # ------------------------------------------------------------------
    # Path registration
    # ------------------------------------------------------------------

    def register(self, path: ExecutionPath) -> None:
        """Register an execution path."""
        self.paths.append(path)
        # Keep sorted by priority (highest first)
        self.paths.sort(key=lambda p: -p.priority)
        logger.info("Registered execution path: %s (priority=%d)", path.name, path.priority)

    def _register_default_paths(self) -> None:
        """Register the built-in execution paths."""

        # ----- Path: play_media_on_youtube -----
        # "play Cradles by Sub Urban on YouTube"
        # "open YouTube and play Cradles"
        # "watch X on YouTube"
        # "play despacito"  (bare play defaults to YouTube)
        self.register(ExecutionPath(
            name="play_media_on_youtube",
            pattern=re.compile(
                # Explicit YouTube / Chrome / browser mention
                r'\b(?:play|watch|listen\s+to)\b.*\b(?:on\s+)?(?:youtube|browser|chrome)\b|'
                r'\b(?:open\s+)?(?:youtube|chrome)\b.*\b(?:play|watch|listen)\b|'
                # Artist pattern: "play X by Y"
                r'\b(?:play|listen\s+to)\s+(?:the\s+(?:song|video|music)\s+)?[\w\s]+\s+by\s+|'
                # Music nouns: "play a song", "play some music", "listen to tracks"
                r'\b(?:play|listen\s+to)\s+(?:(?:a|the|some|this|that|my)\s+)?'
                r'(?:songs?|music|tracks?|albums?|playlists?|mix(?:tape)?|beats?|tunes?|jams?)\b|'
                # Generic catch-all: "play <2+ chars of content>" defaults to YouTube.
                # Excludes game/app contexts so "play a game" doesn't route here.
                r'\b(?:play|listen\s+to)\s+(?!(?:a\s+)?(?:games?|video\s*games?)\b)\w[\w\s]*\w',
                re.IGNORECASE,
            ),
            steps=[
                ExecutionStep(
                    tool="web_search",
                    build_params=_build_web_search_params,
                    extract=lambda result, variables={}: _extract_url_from_search_with_keyword(result, variables),
                    description="Search for the media on YouTube",
                    provides={"found_url"},
                    condition=lambda v: not v.get("found_url"),
                ),
                ExecutionStep(
                    tool="system_control",
                    build_params=_build_open_url_in_chrome,
                    description="Open the found YouTube URL in Chrome",
                    delay=1.0,
                    needs={"found_url"},
                ),
            ],
            description="Search for media on YouTube, then open the URL in Chrome",
            extract_params=_extract_play_media,
            priority=80,
            semantic_intents=[
                "play a song or video on YouTube",
                "listen to music on YouTube",
                "watch a video on YouTube",
                "open YouTube and play something",
                "play a song",
                "listen to some music",
                "play this song for me",
            ],
        ))

        # ----- Path: search_and_open_url -----
        # "find the URL for X and open Chrome to it"
        # "search for X and open the link"
        # "look up X and open it"
        self.register(ExecutionPath(
            name="search_and_open_url",
            pattern=re.compile(
                r'\b(?:find|search|look\s+up)\b.*\b(?:and|then)\s+'
                r'(?:open|launch|go\s+to|navigate)',
                re.IGNORECASE,
            ),
            steps=[
                ExecutionStep(
                    tool="web_search",
                    build_params=_build_web_search_params,
                    extract=lambda result, variables={}: _extract_url_from_search_with_keyword(result, variables),
                    description="Search for the requested content",
                    provides={"found_url"},
                ),
                ExecutionStep(
                    tool="system_control",
                    build_params=_build_open_url_in_chrome,
                    description="Open the found URL in Chrome",
                    delay=1.0,
                    needs={"found_url"},
                ),
            ],
            description="Search for something, then open the found URL",
            extract_params=_extract_search_and_open,
            priority=75,
            semantic_intents=[
                "search for something and open the result",
                "find a website and navigate to it",
                "look up a link and open it in the browser",
            ],
        ))

        # ----- Path: open_website -----
        # "open YouTube"
        # "go to google.com"
        # "open reddit"
        # Must NOT match "open Discord" (desktop app) or "open Chrome" (just browser)
        self.register(ExecutionPath(
            name="open_website",
            pattern=re.compile(
                r'^(?:please\s+)?(?:open|go\s+to|visit|navigate\s+to)\s+'
                r'(?:the\s+)?'
                r'(?:youtube|google|gmail|reddit|twitter|x\.com|github|facebook|'
                r'instagram|twitch|amazon|netflix|spotify|wikipedia|linkedin|'
                r'stackoverflow|stack\s+overflow|'
                r'\w+\.(?:com|org|net|io|dev|tv|co))'
                r'(?:\s|$|\.)',
                re.IGNORECASE,
            ),
            steps=[
                ExecutionStep(
                    tool="system_control",
                    build_params=_build_open_website,
                    description="Open the website in Chrome",
                    delay=0.5,
                ),
            ],
            description="Open a known website directly in Chrome",
            extract_params=_extract_open_website,
            priority=70,
        ))

        # ----- Path: search_only -----
        # "search for the weather"
        # "what is quantum computing"
        # "find info about Python"
        # This is LOW priority — only matches if nothing more specific does
        self.register(ExecutionPath(
            name="search_only",
            pattern=re.compile(
                r'^(?:please\s+)?(?:search\s+(?:for|the\s+web\s+for)\s+|'
                r'find\s+(?:me\s+)?(?:info(?:rmation)?\s+(?:about|on)\s+)?|'
                r'look\s+up\s+|google\s+|what\s+is\s+|who\s+is\s+|'
                r'when\s+(?:was|did|is)\s+|where\s+is\s+|how\s+(?:to|do|does|many|much)\s+)',
                re.IGNORECASE,
            ),
            steps=[
                ExecutionStep(
                    tool="web_search",
                    build_params=_build_web_search_params,
                    description="Search the web for information",
                ),
            ],
            description="Search the web and return results as the answer",
            extract_params=_extract_search_query,
            priority=20,
        ))

        # ----- Path: kill_process -----
        self.register(ExecutionPath(
            name="kill_process",
            pattern=re.compile(
                r'\b(?:kill|stop|close|end|terminate)\b.*\b(?:process|program|app(?:lication)?|task)\b|'
                r'^(?:please\s+)?(?:kill|stop|close|terminate)\s+\w+',
                re.IGNORECASE,
            ),
            steps=[
                ExecutionStep(
                    tool="system_control",
                    build_params=_build_kill_process_params,
                    description="Kill the specified process",
                ),
            ],
            description="Kill/stop a running process",
            extract_params=_extract_kill_process,
            priority=70,
        ))

        # ----- Path: system_info -----
        self.register(ExecutionPath(
            name="system_info",
            pattern=re.compile(
                r'\b(?:what|which|show|tell|get|check|how\s+much|give|list)\b.*'
                r'\b(?:gpu|cpu|processor|ram|memory|disk|storage|hardware|specs?|'
                r'system\s+info(?:rmation)?|network|monitor|display|audio|bluetooth|printer)\b',
                re.IGNORECASE,
            ),
            steps=[
                ExecutionStep(
                    tool="system_map",
                    build_params=_build_system_info_params,
                    description="Query system hardware information",
                ),
            ],
            description="Get system hardware information",
            extract_params=_extract_system_info,
            priority=65,
        ))

        # ----- Path: volume_control -----
        self.register(ExecutionPath(
            name="volume_control",
            pattern=re.compile(
                r'\b(?:set|change|adjust|turn)?\s*(?:the\s+)?volume\b|'
                r'\b(?:mute|unmute)\b|'
                r'\b(?:louder|quieter)\b',
                re.IGNORECASE,
            ),
            steps=[
                ExecutionStep(
                    tool="audio_control",
                    build_params=_build_volume_control_params,
                    description="Adjust system volume",
                ),
            ],
            description="Control system volume",
            extract_params=_extract_volume_control,
            priority=70,
        ))

        # ----- Path: take_screenshot -----
        self.register(ExecutionPath(
            name="take_screenshot",
            pattern=re.compile(
                r'\b(?:take|capture|grab|get)\s+(?:a\s+)?(?:screenshot|screen\s*(?:shot|cap(?:ture)?))\b|'
                r'\bscreenshot\b',
                re.IGNORECASE,
            ),
            steps=[
                ExecutionStep(
                    tool="screen_interact",
                    build_params=_build_screenshot_params,
                    description="Capture a screenshot",
                ),
            ],
            description="Take a screenshot of the screen",
            extract_params=lambda task: {},
            priority=70,
        ))

        # ----- Path: read_file -----
        self.register(ExecutionPath(
            name="read_file",
            pattern=re.compile(
                r'\b(?:read|show|display|cat|view)\s+(?:the\s+)?(?:file\s+)(?:contents?\s+(?:of\s+)?)?[^\s]+|'
                r'\b(?:read|show|display|cat|view)\s+(?:the\s+)?(?:contents?\s+(?:of\s+)?)?[^\s]+\.\w+',
                re.IGNORECASE,
            ),
            steps=[
                ExecutionStep(
                    tool="file_read",
                    build_params=_build_file_read_params,
                    description="Read the specified file",
                ),
            ],
            description="Read and display file contents",
            extract_params=_extract_read_file,
            priority=60,
        ))

        # ----- Path: write_file -----
        self.register(ExecutionPath(
            name="write_file",
            pattern=re.compile(
                r'\b(?:write|save)\b.+\b(?:to|into)\s+(?:[^\s]*[/\\]\w+|[^\s]+\.\w+)',
                re.IGNORECASE,
            ),
            steps=[
                ExecutionStep(
                    tool="file_write",
                    build_params=_build_file_write_params,
                    description="Write content to the specified file",
                ),
            ],
            description="Write content to a file",
            extract_params=_extract_write_file,
            priority=60,
        ))

        # ----- Path: run_python -----
        self.register(ExecutionPath(
            name="run_python",
            pattern=re.compile(
                r'\b(?:run|execute)\s+(?:this\s+)?(?:python\s+)?code\b|'
                r'```python',
                re.IGNORECASE,
            ),
            steps=[
                ExecutionStep(
                    tool="code_execute",
                    build_params=_build_code_execute_params,
                    description="Execute the Python code",
                ),
            ],
            description="Execute Python code",
            extract_params=_extract_run_python,
            priority=55,
        ))

        # ----- Path: install_software -----
        self.register(ExecutionPath(
            name="install_software",
            pattern=re.compile(
                r'^(?:please\s+)?(?:install|setup)\s+(?!.*(?:path|route|handler|middleware))',
                re.IGNORECASE,
            ),
            steps=[
                ExecutionStep(
                    tool="software_control",
                    build_params=_build_install_software_params,
                    description="Install the requested software",
                ),
            ],
            description="Install software package",
            extract_params=_extract_install_software,
            priority=50,
        ))

        # ----- Path: speak_text -----
        # Anchored to start of sentence — "say hello" matches but
        # "what did you say" or "I'd say that's cool" do NOT.
        self.register(ExecutionPath(
            name="speak_text",
            pattern=re.compile(
                r'^(?:please\s+|can\s+you\s+|could\s+you\s+)?'
                r'(?:say|speak|read\s+aloud|tell\s+me)\s+',
                re.IGNORECASE,
            ),
            steps=[
                ExecutionStep(
                    tool="audio_control",
                    build_params=_build_speak_params,
                    description="Speak the requested text",
                ),
            ],
            description="Speak text aloud using TTS",
            extract_params=_extract_speak_text,
            priority=65,
        ))

        # ----- Path: list_windows -----
        self.register(ExecutionPath(
            name="list_windows",
            pattern=re.compile(
                r'\b(?:what|which|list|show)\b.*\b(?:windows?|apps?)\b.*\b(?:open|running|active)\b|'
                r'\b(?:running|active)\b.*\b(?:windows?|apps?)\b',
                re.IGNORECASE,
            ),
            steps=[
                ExecutionStep(
                    tool="window_control",
                    build_params=_build_list_windows_params,
                    description="List all open windows",
                ),
            ],
            description="List currently open windows",
            extract_params=lambda task: {},
            priority=70,
        ))

        # ----- Path: focus_window -----
        self.register(ExecutionPath(
            name="focus_window",
            pattern=re.compile(
                r'\b(?:switch\s+to|focus|activate|bring\s+up)\s+(?:the\s+)?\w+(?:\s+window)?\s*$',
                re.IGNORECASE,
            ),
            steps=[
                ExecutionStep(
                    tool="window_control",
                    build_params=_build_focus_window_params,
                    description="Focus the specified window",
                ),
            ],
            description="Switch focus to a specific window",
            extract_params=_extract_focus_window,
            priority=65,
        ))

        # ----- Path: create_document -----
        self.register(ExecutionPath(
            name="create_document",
            pattern=re.compile(
                r'\b(?:create|write|draft|generate|make|build)\b.*'
                r'\b(?:word|report|memo|proposal|letter|resume|excel|spreadsheet|pdf|document|docx|xlsx)\b',
                re.IGNORECASE,
            ),
            steps=[
                ExecutionStep(
                    tool="document_create",
                    build_params=_build_document_create_params,
                    description="Create the requested document",
                ),
            ],
            description="Create a Word, Excel, or PDF document",
            extract_params=_extract_document_create,
            priority=60,
        ))

        # ----- Path: claude_code_task -----
        self.register(ExecutionPath(
            name="claude_code_task",
            pattern=re.compile(
                r'\b(?:ask|have|get|let|use|tell)\s+(?:claude\s+)?(?:code\s+)?(?:cli\s+)?(?:to\s+)?'
                r'(?:write|code|create|build|fix|debug|refactor|review|implement|add|generate|'
                r'update|modify|edit|change|delete|remove|test|scaffold|architect|design)\b|'
                r'\bclaude\s+code\s*:',
                re.IGNORECASE,
            ),
            steps=[
                ExecutionStep(
                    tool="claude_code",
                    build_params=_build_claude_code_params,
                    description="Delegate coding task to Claude Code CLI",
                ),
            ],
            description="Delegate a coding task to Claude Code CLI",
            extract_params=_extract_claude_code_task,
            priority=85,
        ))

        # ----- Web workflow paths (Phase 3E) -----
        try:
            from sovereign_titan.agents.web_workflows import get_web_workflow_paths
            for wp in get_web_workflow_paths():
                self.register(wp)
        except ImportError:
            logger.debug("Web workflow paths not available")

    # ------------------------------------------------------------------
    # Path matching
    # ------------------------------------------------------------------

    # Patterns indicating conversational/analytical intent — never route
    # these to system action paths OR search_only (force ReAct agent).
    _CONVERSATIONAL_RE = re.compile(
        r'^(?:what|who|why|how|when|where|do you|can you|should|would|could|is it|are there|will)\b'
        r'|'
        r'\b(?:think|opinion|analysis|analyze|explain|describe|discuss|predict|'
        r'consider|believe|feel|mean|define|compare|summarize|tell me about)\b',
        re.IGNORECASE,
    )

    # Personal / introspective / opinion patterns — queries directed at the
    # agent's own state, beliefs, or capabilities.  These must ALWAYS go to
    # the ReAct agent (never deterministic paths).
    _INTROSPECTIVE_RE = re.compile(
        r'^(?:what do you|how do you|do you|are you|have you|can you|tell me about yourself)\b'
        r'|'
        r'\b(?:your\s+(?:thoughts?|opinion|feelings?|experience|capabilities?|memory|status))\b'
        r'|'
        r'\b(?:how\s+much|how\s+many|how\s+often)\b.*\b(?:you|your|thinking|thought)\b'
        r'|'
        r'\b(?:what\s+have\s+you\s+been|what\s+are\s+you\s+doing|what\s+do\s+you\s+think)\b',
        re.IGNORECASE,
    )

    # System action paths that should never match conversational queries
    _SYSTEM_ACTION_PATHS = frozenset({
        "kill_process", "install_software", "open_app", "open_url",
    })

    # All deterministic paths that should never match introspective queries
    _DETERMINISTIC_PATHS = frozenset({
        "kill_process", "install_software", "open_app", "open_url",
        "search_only", "search_and_open", "play_media", "open_website",
    })

    def match(self, task: str) -> Optional[Tuple[ExecutionPath, Dict[str, str]]]:
        """Find the best execution path for a task.

        Returns (path, extracted_params) or None if no path matches.
        Considers outcome history to prefer paths with higher success rates.
        """
        # Exclude math expressions — let the ReAct agent handle these
        # (it has the calculator tool).  But skip if the query is clearly
        # about running code (e.g., "Run this Python code: print(2+2)").
        if _MATH_RE.search(task) and not re.search(
            r'\b(?:run|execute|code|python|script)\b', task, re.IGNORECASE,
        ):
            return None

        # Detect conversational/analytical intent — long queries or
        # questions should never be routed to system control actions.
        is_conversational = bool(self._CONVERSATIONAL_RE.search(task)) or len(task) > 300

        # Detect introspective/personal queries directed at the agent itself —
        # these must ALWAYS go to the ReAct agent, never deterministic paths.
        is_introspective = bool(self._INTROSPECTIVE_RE.search(task))
        if is_introspective:
            logger.debug("Introspective query detected, forcing ReAct: %s", task[:80])
            return None

        candidates: List[Tuple[float, ExecutionPath, Dict[str, str]]] = []

        for path in self.paths:
            matched = path.pattern.search(task)

            # Semantic intent matching — if the path has intents and a
            # semantic matcher is available, check cosine similarity.
            if not matched and path.semantic_intents:
                matched = self._semantic_match_path(task, path)

            if matched:
                # Conversational guard: never route questions, opinions,
                # or long pasted text to system action paths.
                if is_conversational and path.name in self._SYSTEM_ACTION_PATHS:
                    logger.debug(
                        "Skipping system path '%s' — conversational intent detected: %s",
                        path.name, task[:80],
                    )
                    continue

                # search_only is a broad catch-all — skip if the query
                # contains keywords that belong to a specific tool.
                if path.name == "search_only" and _SEARCH_ONLY_EXCLUSION_RE.search(task):
                    continue

                # create_document should not fire for research-oriented tasks
                if path.name == "create_document" and _CREATE_DOC_EXCLUSION_RE.search(task):
                    continue

                params = {}
                if path.extract_params:
                    params = path.extract_params(task)

                # Score = priority * success_rate_weight
                outcome = self.outcomes.get(path.name)
                if outcome and outcome.total >= 3:
                    # Weight by success rate once we have enough data
                    score = path.priority * (0.5 + 0.5 * outcome.success_rate)
                else:
                    score = path.priority

                candidates.append((score, path, params))

        if not candidates:
            return None

        # Sort by score descending, pick the best
        candidates.sort(key=lambda x: -x[0])
        best_score, best_path, best_params = candidates[0]

        logger.info(
            "Matched execution path '%s' (score=%.1f) for: %s",
            best_path.name, best_score, task[:80],
        )
        return best_path, best_params

    # ------------------------------------------------------------------
    # Path execution
    # ------------------------------------------------------------------

    def _build_step_graph(self, path: ExecutionPath) -> StepGraph:
        """Build a StepGraph from an ExecutionPath's steps."""
        graph = StepGraph()
        for i, step in enumerate(path.steps):
            node = StepNode(
                id=f"s{i + 1}",
                tool=step.tool,
                description=step.description,
                provides=set(step.provides) if step.provides else set(),
                needs=set(step.needs) if step.needs else set(),
            )
            graph.add_step(node)
        return graph

    def _validate_path(self, path: ExecutionPath) -> Optional[str]:
        """Validate a path's step ordering via StepGraph.

        Returns None if valid, or an error message string if invalid.
        """
        try:
            graph = self._build_step_graph(path)
            graph.validate()
            # Also run semantic rules
            from sovereign_titan.agents.step_rules import StepOrderValidator
            validator = StepOrderValidator()
            violations = validator.validate(graph)
            errors = [v for v in violations if v.severity == "error"]
            if errors:
                return errors[0].message
        except StepOrderError as exc:
            return str(exc)
        except Exception as exc:
            logger.debug("Step graph validation skipped: %s", exc)
        return None

    def execute(
        self,
        path: ExecutionPath,
        params: Dict[str, str],
        task: str,
        visual_verify_fn: Optional[Callable] = None,
    ) -> Dict[str, Any]:
        """Execute a path step-by-step, returning a result dict.

        Returns:
            {
                "answer": str,
                "reasoning_trace": list,
                "tools_used": list,
                "iterations": int,
                "path_name": str,
                "success": bool,
            }
        """
        # Validate step ordering before execution
        validation_error = self._validate_path(path)
        if validation_error:
            logger.error("Path '%s' failed validation: %s", path.name, validation_error)
            self.record_outcome(path.name, False, validation_error)
            return {
                "answer": f"Workflow '{path.name}' has an ordering error: {validation_error}",
                "reasoning_trace": [],
                "tools_used": [],
                "iterations": 0,
                "path_name": path.name,
                "success": False,
            }

        variables = dict(params)
        reasoning_trace = []
        tools_used = []
        last_result = None
        success = True
        answer_parts = []

        for i, step in enumerate(path.steps):
            step_num = i + 1
            logger.info(
                "Path '%s' step %d/%d: %s -> %s",
                path.name, step_num, len(path.steps),
                step.tool, step.description,
            )

            # Conditional step — skip if condition returns False
            if step.condition is not None:
                try:
                    if not step.condition(variables):
                        logger.info("Step %d skipped (condition not met)", step_num)
                        continue
                except Exception as exc:
                    logger.warning("Step %d condition check failed: %s", step_num, exc)

            # Check that all needed variables exist before building params
            if step.needs:
                missing = {v for v in step.needs if v not in variables or not variables.get(v)}
                if missing:
                    logger.error(
                        "Step %d requires %s but they are missing from variables",
                        step_num, missing,
                    )
                    success = False
                    # Identify which prior step should have provided the variable
                    for var in missing:
                        provider = None
                        for j, prev_step in enumerate(path.steps[:i]):
                            if var in prev_step.provides:
                                provider = j + 1
                        if provider:
                            answer_parts.append(
                                f"Step {step_num} requires '{var}' from step "
                                f"{provider}, but it was not produced"
                            )
                        else:
                            answer_parts.append(
                                f"Step {step_num} requires '{var}' but no "
                                f"prior step provides it"
                            )
                    break

            # For create_document: generate content if user expects
            # model-written text (e.g. "write a 1000 word doc on X")
            if path.name == "create_document" and step.tool == "document_create":
                logger.info(
                    "create_document content check: last_result=%s, 'content' in vars=%s, model=%s",
                    last_result is not None, "content" in variables, self.model is not None,
                )
                if last_result is None and "content" not in variables:
                    generated = self._generate_document_content(task, variables)
                    if generated:
                        variables["content"] = generated
                        logger.info("Injected %d words of generated content", len(generated.split()))
                    else:
                        logger.warning("Content generation returned None")

            # Build parameters for this step
            try:
                tool_params = step.build_params(task, variables, last_result)
            except Exception as exc:
                logger.error("Failed to build params for step %d: %s", step_num, exc)
                success = False
                answer_parts.append(f"Failed at step {step_num}: could not prepare parameters.")
                break

            # Execute the tool (with retry support)
            max_attempts = (step.max_retries + 1) if step.on_fail == "retry" else 1
            result = None
            step_failed = False

            for attempt in range(max_attempts):
                tools_used.append({"tool": step.tool, "input": tool_params})
                reasoning_trace.append({
                    "thought": f"Step {step_num}/{len(path.steps)}: {step.description}"
                               + (f" (attempt {attempt + 1}/{max_attempts})" if max_attempts > 1 else ""),
                    "action": step.tool,
                    "action_input": tool_params,
                })

                try:
                    result = self.tools.execute(step.tool, **tool_params)
                except Exception as exc:
                    logger.error("Step %d tool execution failed: %s", step_num, exc)
                    reasoning_trace[-1]["observation"] = f"Error: {exc}"
                    # Record failure in tool memory
                    if self._tool_memory:
                        try:
                            self._tool_memory.record(
                                f"exec_path:{path.name}", step.tool,
                                tool_params, False, str(exc)[:200],
                            )
                        except Exception:
                            pass
                    if attempt < max_attempts - 1:
                        logger.info("Retrying step %d (%d/%d)", step_num, attempt + 2, max_attempts)
                        continue
                    step_failed = True
                    answer_parts.append(f"Failed at step {step_num}: {exc}")
                    break

                last_result = result
                result_str = str(result.output if result.success else result.error)
                reasoning_trace[-1]["observation"] = result_str[:500]

                # Record outcome in tool memory
                if self._tool_memory:
                    try:
                        self._tool_memory.record(
                            f"exec_path:{path.name}", step.tool,
                            tool_params, result.success,
                            str(result.error)[:200] if not result.success else "",
                        )
                    except Exception:
                        pass

                if result.success:
                    break  # Success — exit retry loop

                # Step failed
                if attempt < max_attempts - 1:
                    logger.info("Step %d failed, retrying (%d/%d): %s",
                                step_num, attempt + 2, max_attempts, result.error)
                    continue
                step_failed = True

            if step_failed:
                if step.on_fail == "skip":
                    logger.info("Step %d failed but on_fail=skip, continuing", step_num)
                    continue
                # "abort" or exhausted retries
                logger.warning("Step %d failed: %s", step_num, result.error if result else "unknown")
                success = False
                answer_parts.append(
                    f"Step {step_num} ({step.tool}) failed: "
                    f"{result.error if result else 'execution error'}"
                )
                break

            # Visual verification for program launches
            if visual_verify_fn and step.tool == "system_control":
                verified = visual_verify_fn(result, step.tool, tool_params)
                if verified != str(result):
                    answer_parts.append(verified)

            # Extract variables for next step
            if step.extract:
                try:
                    extracted = step.extract(result, variables)
                    variables.update(extracted)
                    logger.debug("Extracted variables: %s", extracted)

                    # Verify provides were actually produced
                    if step.provides:
                        for var in step.provides:
                            if var in extracted and not extracted[var]:
                                success = False
                                answer_parts.append(
                                    f"Step {step_num} was expected to produce "
                                    f"'{var}' but returned an empty value"
                                )
                                break

                    if not success:
                        break

                    # Abort if we needed a URL but didn't find one
                    if "found_url" in extracted and not extracted["found_url"]:
                        success = False
                        answer_parts.append(
                            f"Could not find a URL in the search results."
                        )
                        break
                except Exception as exc:
                    logger.warning("Variable extraction failed at step %d: %s", step_num, exc)

            # Delay for UI to settle
            if step.delay > 0:
                import time as _time
                _time.sleep(step.delay)

        # Build final answer
        if success:
            answer = self._build_success_answer(path, variables, tools_used, last_result)
        else:
            answer = " ".join(answer_parts) if answer_parts else "The workflow failed."

        # Record outcome
        self.record_outcome(path.name, success, "" if success else answer)

        return {
            "answer": answer,
            "reasoning_trace": reasoning_trace,
            "tools_used": tools_used,
            "iterations": len(path.steps),
            "path_name": path.name,
            "success": success,
        }

    def _generate_document_content(
        self, task: str, variables: Dict[str, str],
    ) -> Optional[str]:
        """Research a topic via web searches, then use the model to synthesize
        findings into a professionally formatted Markdown document.

        Pipeline:
          1. Run 3-4 targeted web searches to gather source material
          2. Combine all search results as research context
          3. Model synthesizes into Markdown (headings, sections, bullets)
          4. Return content ready for document_create's Markdown parser

        Returns the generated Markdown text, or None if generation is not
        needed or subsystems are unavailable.
        """
        if not self.model:
            return None

        # Check if the task implies content should be generated
        word_match = _DOC_NEEDS_CONTENT_RE.search(task)
        needs_write = _DOC_WRITE_ABOUT_RE.search(task)

        if not word_match and not needs_write:
            return None

        title = variables.get("title", "")
        topic = title or task
        word_count = int(word_match.group(1)) if word_match else 500
        word_count = min(word_count, 3000)

        # ----- Step 1: Web research -----
        research_context = ""
        if self.tools:
            # Generate 3 search queries covering different angles
            queries = [topic]
            try:
                query_prompt = (
                    f"Given this document topic: \"{topic}\"\n"
                    f"Generate 2 additional specific web search queries that would "
                    f"gather useful facts, statistics, and details for a {word_count}-word "
                    f"document. Return ONLY the queries, one per line, no numbering."
                )
                extra = self.model.generate(
                    prompt=query_prompt,
                    system="Return only search queries, one per line.",
                    temperature=0.3,
                    max_tokens=128,
                )
                if extra:
                    for line in extra.strip().split("\n"):
                        line = line.strip().lstrip("0123456789.-) ")
                        if line and len(line) > 5:
                            queries.append(line[:150])
            except Exception:
                pass

            # Run searches (max 4 queries)
            search_results = []
            for q in queries[:4]:
                try:
                    result = self.tools.execute("web_search", query=q, max_results=3)
                    if result.success and result.output:
                        search_results.append(
                            f"[Search: {q}]\n{str(result.output)[:1500]}"
                        )
                        logger.info("Document research search: '%s'", q[:60])
                except Exception as exc:
                    logger.debug("Document research search failed for '%s': %s", q[:60], exc)

            if search_results:
                research_context = "\n\n".join(search_results)
                logger.info(
                    "Gathered %d search results (%d chars) for document research",
                    len(search_results), len(research_context),
                )

        # ----- Step 2: Synthesize into formatted Markdown -----
        research_section = ""
        if research_context:
            # Cap research context to leave room for generation
            if len(research_context) > 6000:
                research_context = research_context[:6000] + "\n[...truncated]"
            research_section = (
                f"\n\nHere is research material gathered from web searches. "
                f"Use these facts, data, and details to write accurate, "
                f"well-sourced content:\n\n{research_context}\n"
            )

        prompt = (
            f"Write a professional document about: {topic}\n"
            f"{research_section}\n"
            f"Requirements:\n"
            f"- Approximately {word_count} words\n"
            f"- Use Markdown formatting for the document_create tool:\n"
            f"  # for main headings, ## for subheadings, ### for sub-subheadings\n"
            f"  - for bullet points, 1. for numbered lists\n"
            f"  **bold** for emphasis, *italic* for terms\n"
            f"  --- for page breaks between major sections\n"
            f"- Structure: Introduction, multiple body sections with data, Conclusion\n"
            f"- Include specific facts, statistics, and examples from the research\n"
            f"- Professional, informative tone\n\n"
            f"Write the complete document content now using Markdown formatting:"
        )

        try:
            max_tokens = min(word_count * 2, 4096)
            # Build system prompt — inject skill content if available
            doc_system = (
                "You are Sovereign Titan, a professional document writer. "
                "Write well-structured, factual content using Markdown formatting. "
                "Use # headings, ## subheadings, **bold**, *italic*, - bullets, "
                "and --- page breaks. Output ONLY the document content, no commentary."
            )
            if self._skill_registry:
                try:
                    skill_content = self._skill_registry.get_matched_content(task)
                    if skill_content:
                        # Inject skill guidance (truncated to avoid overwhelming the context)
                        doc_system += (
                            "\n\nFollow these additional guidelines:\n"
                            + skill_content[:3000]
                        )
                except Exception:
                    pass
            content = self.model.generate(
                prompt=prompt,
                system=doc_system,
                temperature=0.5,
                max_tokens=max_tokens,
            )
            if content and len(content.split()) > 50:
                logger.info(
                    "Generated %d words of document content for '%s' "
                    "(from %d research sources)",
                    len(content.split()), title[:60], len(search_results) if self.tools else 0,
                )
                return content
        except Exception as exc:
            logger.warning("Document content generation failed: %s", exc)

        return None

    def execute_streaming(
        self,
        path: ExecutionPath,
        params: Dict[str, str],
        task: str,
        visual_verify_fn: Optional[Callable] = None,
    ) -> Generator[Dict[str, Any], None, None]:
        """Execute a path step-by-step, yielding events for streaming.

        Yields the same event types as ReActAgent.run_streaming().
        """
        # Validate step ordering before execution
        validation_error = self._validate_path(path)
        if validation_error:
            logger.error("Path '%s' failed validation: %s", path.name, validation_error)
            self.record_outcome(path.name, False, validation_error)
            yield {"type": "answer", "content": f"Workflow '{path.name}' has an ordering error: {validation_error}"}
            return

        variables = dict(params)
        tools_used = []
        last_result = None
        success = True
        error_msg = ""

        yield {
            "type": "thought",
            "content": f"Using execution path '{path.name}': {path.description}",
        }

        for i, step in enumerate(path.steps):
            step_num = i + 1

            # Conditional step — skip if condition returns False
            if step.condition is not None:
                try:
                    if not step.condition(variables):
                        logger.info("Step %d skipped (condition not met)", step_num)
                        continue
                except Exception as exc:
                    logger.warning("Step %d condition check failed: %s", step_num, exc)

            # Check that all needed variables exist before building params
            if step.needs:
                missing = {v for v in step.needs if v not in variables or not variables.get(v)}
                if missing:
                    provider_info = []
                    for var in missing:
                        provider = None
                        for j, prev_step in enumerate(path.steps[:i]):
                            if var in prev_step.provides:
                                provider = j + 1
                        if provider:
                            provider_info.append(
                                f"Step {step_num} requires '{var}' from step "
                                f"{provider}, but it was not produced"
                            )
                        else:
                            provider_info.append(
                                f"Step {step_num} requires '{var}' but no "
                                f"prior step provides it"
                            )
                    success = False
                    error_msg = "; ".join(provider_info)
                    break

            # For create_document: generate content if user expects
            # model-written text (e.g. "write a 1000 word doc on X")
            if (
                path.name == "create_document"
                and step.tool == "document_create"
                and last_result is None
                and "content" not in variables
            ):
                yield {
                    "type": "thought",
                    "content": "Researching topic and generating document content...",
                }
                generated = self._generate_document_content(task, variables)
                if generated:
                    variables["content"] = generated
                    yield {
                        "type": "thought",
                        "content": f"Research complete — generated {len(generated.split())} words of formatted content",
                    }

            # Build parameters
            try:
                tool_params = step.build_params(task, variables, last_result)
            except Exception as exc:
                success = False
                error_msg = f"Failed to prepare step {step_num}: {exc}"
                break

            # Execute with retry support
            max_attempts = (step.max_retries + 1) if step.on_fail == "retry" else 1
            result = None
            step_failed = False

            for attempt in range(max_attempts):
                suffix = f" (attempt {attempt + 1}/{max_attempts})" if max_attempts > 1 else ""
                yield {
                    "type": "thought",
                    "content": f"Step {step_num}/{len(path.steps)}: {step.description}{suffix}",
                }
                yield {"type": "tool_call", "tool": step.tool, "input": tool_params}
                yield {"type": "status", "content": f"running {step.tool}..."}

                try:
                    result = self.tools.execute(step.tool, **tool_params)
                except Exception as exc:
                    yield {
                        "type": "tool_result",
                        "tool": step.tool,
                        "output": str(exc),
                        "success": False,
                    }
                    # Record failure in tool memory
                    if self._tool_memory:
                        try:
                            self._tool_memory.record(
                                f"exec_path:{path.name}", step.tool,
                                tool_params, False, str(exc)[:200],
                            )
                        except Exception:
                            pass
                    if attempt < max_attempts - 1:
                        continue
                    step_failed = True
                    error_msg = f"Step {step_num} failed: {exc}"
                    break

                tools_used.append({"tool": step.tool, "input": tool_params})
                last_result = result
                result_str = str(result.output if result.success else result.error)

                yield {
                    "type": "tool_result",
                    "tool": step.tool,
                    "output": result_str[:1000],
                    "success": result.success,
                }

                # Record outcome in tool memory
                if self._tool_memory:
                    try:
                        self._tool_memory.record(
                            f"exec_path:{path.name}", step.tool,
                            tool_params, result.success,
                            str(result.error)[:200] if not result.success else "",
                        )
                    except Exception:
                        pass

                if result.success:
                    break  # Success — exit retry loop

                if attempt < max_attempts - 1:
                    continue
                step_failed = True

            if step_failed:
                if step.on_fail == "skip":
                    logger.info("Step %d failed but on_fail=skip, continuing", step_num)
                    continue
                success = False
                error_msg = (
                    f"Step {step_num} ({step.tool}) failed: "
                    f"{result.error if result else 'execution error'}"
                )
                break

            # Extract variables
            if step.extract:
                try:
                    extracted = step.extract(result, variables)
                    variables.update(extracted)

                    # Verify provides were actually produced
                    if step.provides:
                        for var in step.provides:
                            if var in extracted and not extracted[var]:
                                success = False
                                error_msg = (
                                    f"Step {step_num} was expected to produce "
                                    f"'{var}' but returned an empty value"
                                )
                                break
                    if not success:
                        break

                    if "found_url" in extracted and not extracted["found_url"]:
                        success = False
                        error_msg = "Could not find a URL in the search results."
                        break
                except Exception as exc:
                    logger.warning("Extraction failed: %s", exc)

            # Delay
            if step.delay > 0:
                import time as _time
                _time.sleep(step.delay)

        # Final answer
        if success:
            answer = self._build_success_answer(path, variables, tools_used, last_result)
        else:
            answer = error_msg or "The workflow failed."

        self.record_outcome(path.name, success, "" if success else answer)

        yield {"type": "answer", "content": answer}

    # ------------------------------------------------------------------
    # Answer generation
    # ------------------------------------------------------------------

    def _build_success_answer(
        self,
        path: ExecutionPath,
        variables: Dict[str, str],
        tools_used: List[Dict],
        last_result: Any,
    ) -> str:
        """Build a natural-language success answer for a completed path."""
        name = path.name

        if name == "play_media_on_youtube":
            media = variables.get("media_name", "the media")
            url = variables.get("found_url", "")
            return f"Found and opened {media} on YouTube. URL: {url}"

        if name == "search_and_open_url":
            url = variables.get("found_url", "")
            query = variables.get("query", "")
            return f"Found a result for '{query}' and opened it in Chrome. URL: {url}"

        if name == "open_website":
            site = variables.get("site_name", variables.get("url", "the website"))
            return f"Opened {site} in Chrome."

        if name == "search_only":
            # For search-only, return the actual search results
            if last_result and hasattr(last_result, "output"):
                return str(last_result.output)
            return str(last_result) if last_result else "Search completed."

        if name == "kill_process":
            target = variables.get("target", "the process")
            return f"Killed process: {target}"

        if name == "system_info":
            if last_result and hasattr(last_result, "output"):
                return str(last_result.output)
            return "System information retrieved."

        if name == "volume_control":
            action = variables.get("action", "adjusted")
            level = variables.get("level", "")
            if action == "mute":
                return "System audio muted."
            if action == "unmute":
                return "System audio unmuted."
            if level:
                return f"Volume set to {level}%."
            return f"Volume {action}."

        if name == "take_screenshot":
            return "Screenshot captured."

        if name == "read_file":
            if last_result and hasattr(last_result, "output"):
                return str(last_result.output)
            return "File read completed."

        if name == "write_file":
            path = variables.get("path", "the file")
            return f"Content written to {path}."

        if name == "run_python":
            if last_result and hasattr(last_result, "output"):
                return f"Code execution result:\n{last_result.output}"
            return "Code executed."

        if name == "install_software":
            software = variables.get("software", "the software")
            return f"Installation of {software} completed."

        if name == "speak_text":
            return "Text spoken aloud."

        if name == "list_windows":
            if last_result and hasattr(last_result, "output"):
                return str(last_result.output)
            return "Window list retrieved."

        if name == "focus_window":
            window = variables.get("window", "the window")
            return f"Switched focus to {window}."

        if name == "create_document":
            title = variables.get("title", "")
            doc_path = variables.get("path", "")
            action = variables.get("action", "document")
            label = {"word": "Word document", "excel": "Excel spreadsheet",
                      "pdf": "PDF"}.get(action, "document")
            if doc_path:
                return f"Created {label}: {doc_path}" + (f" — {title}" if title else "")
            if last_result and hasattr(last_result, "output"):
                return str(last_result.output)
            return f"Created {label}." + (f" Title: {title}" if title else "")

        if name == "claude_code_task":
            if last_result and hasattr(last_result, "output"):
                output = str(last_result.output)
                cost = ""
                if hasattr(last_result, "metadata") and last_result.metadata:
                    c = last_result.metadata.get("cost_usd", 0)
                    if c:
                        cost = f"\n(Cost: ${c:.4f})"
                if len(output) > 3000:
                    output = output[:3000] + "\n... [truncated]"
                return f"Claude Code completed the task:{cost}\n\n{output}"
            return "Claude Code completed the task."

        # Generic
        steps_desc = ", ".join(t["tool"] for t in tools_used)
        return f"Completed workflow '{name}' using: {steps_desc}."

    # ------------------------------------------------------------------
    # Outcome persistence
    # ------------------------------------------------------------------

    def record_outcome(self, path_name: str, success: bool, error: str = "") -> None:
        """Record the outcome of a path execution."""
        if path_name not in self.outcomes:
            self.outcomes[path_name] = PathOutcome(path_name=path_name)

        outcome = self.outcomes[path_name]
        if success:
            outcome.success_count += 1
        else:
            outcome.fail_count += 1
            outcome.last_error = error[:200]
        outcome.last_used = time.time()

        self._save_outcomes()

    def _outcomes_path(self) -> str:
        return os.path.join(self.persist_dir, self.OUTCOMES_FILE)

    def _load_outcomes(self) -> None:
        path = self._outcomes_path()
        if not os.path.exists(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for name, record in data.items():
                self.outcomes[name] = PathOutcome.from_dict(record)
            logger.info("Loaded %d path outcomes", len(self.outcomes))
        except Exception as exc:
            logger.warning("Failed to load path outcomes: %s", exc)

    def _save_outcomes(self) -> None:
        import tempfile
        path = self._outcomes_path()
        target_dir = os.path.dirname(path) or "."
        data = {name: o.to_dict() for name, o in self.outcomes.items()}
        try:
            fd, tmp = tempfile.mkstemp(dir=target_dir, suffix=".tmp", prefix=".po_")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path)
        except Exception as exc:
            logger.warning("Failed to save path outcomes: %s", exc)
            try:
                os.unlink(tmp)
            except OSError:
                pass

    def get_stats(self) -> Dict[str, Any]:
        """Return stats about registered paths and outcomes."""
        return {
            "registered_paths": len(self.paths),
            "path_names": [p.name for p in self.paths],
            "outcomes": {
                name: {
                    "success": o.success_count,
                    "fail": o.fail_count,
                    "rate": f"{o.success_rate:.0%}",
                }
                for name, o in self.outcomes.items()
            },
        }
