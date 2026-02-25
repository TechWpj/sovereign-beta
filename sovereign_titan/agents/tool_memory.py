"""Persistent tool outcome memory for the ReAct agent.

Records which tools succeed/fail for different action types so the agent
can learn from past experience and pick better tools on future attempts.
"""
from __future__ import annotations

import json
import logging
import os
import re
import time
from typing import Any, Dict, List, Optional

logger = logging.getLogger("ToolOutcomeMemory")


# ---------------------------------------------------------------------------
# Action-type classification
# ---------------------------------------------------------------------------

_ACTION_PATTERNS: List[tuple] = [
    ("open_program", re.compile(
        r"\b(open|launch|start|run)\b.*(app|program|calculator|notepad|chrome|firefox|"
        r"edge|explorer|cmd|powershell|code|spotify|discord|steam|vlc|taskmgr|"
        r"task\s*manager|mspaint|paint|winword|word|excel|outlook|terminal|browser|"
        r"settings|control\s*panel|snipping\s*tool|obs|gimp|audacity|blender)\b", re.I)),
    ("kill_process", re.compile(
        r"\b(kill|stop|end|terminate|close)\b.*(process|task|program|app)\b|"
        r"\b(kill|terminate)\b\s+\w+", re.I)),
    # calculate before web_search so "what is 2+2" routes to calculate
    ("calculate", re.compile(
        r"\b(calculate|compute|math|solve|equation)\b|what\s*is\s*\d", re.I)),
    # open_url must be before play_media so "open youtube.com" -> open_url not play_media
    ("open_url", re.compile(
        r"\b(go\s*to|open|visit|navigate)\b.*\b(url|http|www|\.com|\.org|\.net|website|"
        r"youtube|reddit|twitter|github|google)\b", re.I)),
    ("play_media", re.compile(
        r"\b(play|stream)\b.*(song|video|music|spotify|media)\b", re.I)),
    ("web_search", re.compile(
        r"\b(search|find|look\s*up|google|bing)\b(?!.*\bfile\b)", re.I)),
    ("file_read", re.compile(
        r"\b(read|show|display|cat|view)\b.*(file|document|log|config|txt|json|csv)\b", re.I)),
    ("file_write", re.compile(
        r"\b(write|save|create|append)\b.*(file|document|note|txt|json)\b", re.I)),
    ("file_delete", re.compile(
        r"\b(delete|remove|erase)\b.*(file|folder|directory|document)\b", re.I)),
    ("run_code", re.compile(
        r"\b(run|execute)\b.*(code|script|python|program)\b", re.I)),
    ("screenshot", re.compile(
        r"\b(screenshot|screen\s*capture|screen\s*shot|snap\s*shot)\b|"
        r"\bcapture\b.*\bscreen\b", re.I)),
    ("audio_control", re.compile(
        r"\b(volume|mute|unmute|speak|say|read\s*aloud|listen|record|audio|sound)\b", re.I)),
    ("manage_service", re.compile(
        r"\b(service|daemon)\b.*(start|stop|restart|status)\b|"
        r"\b(start|stop|restart)\b.*(service|daemon)\b", re.I)),
    ("install_software", re.compile(
        r"\b(install|uninstall|upgrade|update)\b", re.I)),
    ("system_info", re.compile(
        r"\b(hardware|cpu|gpu|ram|memory|disks?|system\s*info|specs?|temperatures?|"
        r"monitors?|displays?|audio\s*devices?|bluetooth|printers?|networks?|"
        r"processes|services?|storage|motherboard|bios|cameras?|usb|startup)\b", re.I)),
    ("docker_wsl", re.compile(
        r"\b(docker|containers?|wsl|linux)\b", re.I)),
    ("network_control", re.compile(
        r"\b(wifi|connect|disconnect|adapter|firewall)\b", re.I)),
    ("power_control", re.compile(
        r"\b(shut\s*down|restart|reboot|sleep|lock|hibernate)\b", re.I)),
    ("web_fetch", re.compile(
        r"\b(fetch|scrape|download|get)\b.*(page|url|website|content|article)\b", re.I)),
    ("file_ops", re.compile(
        r"\b(read|write|delete|create|move|copy|rename)\b.*(file|folder|directory|document)\b", re.I)),
]


def classify_action(text: str) -> str:
    """Classify a user request / tool action into a category."""
    for action_type, pattern in _ACTION_PATTERNS:
        if pattern.search(text):
            return action_type
    return "general"


# ---------------------------------------------------------------------------
# Outcome record
# ---------------------------------------------------------------------------

class OutcomeRecord:
    """A single aggregated record of tool usage for an action type."""

    __slots__ = ("tool", "params_summary", "success", "fail_count",
                 "success_count", "last_error", "last_used")

    def __init__(self, tool: str, params_summary: str = "",
                 success: bool = True, fail_count: int = 0,
                 success_count: int = 0, last_error: str = "",
                 last_used: float = 0.0):
        self.tool = tool
        self.params_summary = params_summary
        self.success = success
        self.fail_count = fail_count
        self.success_count = success_count
        self.last_error = last_error
        self.last_used = last_used or time.time()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tool": self.tool,
            "params_summary": self.params_summary,
            "success": self.success,
            "fail_count": self.fail_count,
            "success_count": self.success_count,
            "last_error": self.last_error,
            "last_used": self.last_used,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "OutcomeRecord":
        return cls(
            tool=d.get("tool", ""),
            params_summary=d.get("params_summary", ""),
            success=d.get("success", True),
            fail_count=d.get("fail_count", 0),
            success_count=d.get("success_count", 0),
            last_error=d.get("last_error", ""),
            last_used=d.get("last_used", 0.0),
        )


# ---------------------------------------------------------------------------
# Main memory class
# ---------------------------------------------------------------------------

class ToolOutcomeMemory:
    """Records which tools succeed/fail for different action types.

    Persists to a JSON file so knowledge survives restarts.
    Provides lookup: given an action description, which tools have
    worked before and which have failed?
    """

    def __init__(self, path: str = "./tool_outcomes.json"):
        self._path = path
        self._outcomes: Dict[str, List[OutcomeRecord]] = {}
        self._load()

    # -- Persistence --------------------------------------------------------

    def _load(self):
        """Load outcomes from disk."""
        if not os.path.exists(self._path):
            return
        try:
            with open(self._path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            for action_type, records in raw.items():
                self._outcomes[action_type] = [
                    OutcomeRecord.from_dict(r) for r in records
                ]
            logger.info("Loaded tool outcomes from %s (%d action types)",
                        self._path, len(self._outcomes))
        except Exception as exc:
            logger.warning("Failed to load tool outcomes from %s: %s",
                           self._path, exc)

    def _save(self):
        """Persist outcomes to disk using atomic write (temp + rename)."""
        try:
            import tempfile
            raw = {}
            for action_type, records in self._outcomes.items():
                raw[action_type] = [r.to_dict() for r in records]
            target_dir = os.path.dirname(self._path) or "."
            os.makedirs(target_dir, exist_ok=True)
            # Atomic write: write to temp file, then rename
            fd, tmp_path = tempfile.mkstemp(
                dir=target_dir, suffix=".tmp", prefix=".tool_outcomes_",
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(raw, f, indent=2)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp_path, self._path)
            except Exception:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
                raise
        except Exception as exc:
            logger.warning("Failed to save tool outcomes to %s: %s",
                           self._path, exc)

    # -- Recording ----------------------------------------------------------

    def _params_summary(self, tool_input: dict) -> str:
        """Create a short summary of params for matching."""
        keys = sorted(tool_input.keys())[:3]
        parts = []
        for k in keys:
            v = str(tool_input.get(k, ""))[:40]
            parts.append(f"{k}={v}")
        return "; ".join(parts)

    def record(self, action_type: str, tool_name: str,
               tool_input: dict, success: bool, error: str = ""):
        """Record a tool execution outcome."""
        records = self._outcomes.setdefault(action_type, [])
        summary = self._params_summary(tool_input)

        # Find existing record for this tool
        existing = None
        for rec in records:
            if rec.tool == tool_name:
                existing = rec
                break

        if existing:
            if success:
                existing.success_count += 1
                existing.success = True
            else:
                existing.fail_count += 1
                existing.last_error = error[:200]
                # Only mark as failed if it has never succeeded
                if existing.success_count == 0:
                    existing.success = False
            existing.params_summary = summary
            existing.last_used = time.time()
        else:
            records.append(OutcomeRecord(
                tool=tool_name,
                params_summary=summary,
                success=success,
                fail_count=0 if success else 1,
                success_count=1 if success else 0,
                last_error="" if success else error[:200],
                last_used=time.time(),
            ))

        self._save()

    # -- Querying -----------------------------------------------------------

    def get_working_tools(self, action_type: str) -> List[str]:
        """Return tools that have succeeded for this action type."""
        records = self._outcomes.get(action_type, [])
        return [r.tool for r in records if r.success_count > 0]

    def get_failed_tools(self, action_type: str) -> List[str]:
        """Return tools that have failed for this action type."""
        records = self._outcomes.get(action_type, [])
        return [r.tool for r in records
                if r.fail_count > 0 and r.success_count == 0]

    def suggest_alternative(self, action_type: str,
                            failed_tool: str) -> Optional[str]:
        """Suggest a different tool that has worked for this action type.

        Returns the tool with the highest success rate (excluding failed_tool).
        """
        records = self._outcomes.get(action_type, [])
        best_tool = None
        best_rate = -1.0
        for rec in records:
            if rec.tool == failed_tool or rec.success_count == 0:
                continue
            total = rec.success_count + rec.fail_count
            rate = rec.success_count / total if total > 0 else 0.0
            if rate > best_rate:
                best_rate = rate
                best_tool = rec.tool
        return best_tool

    def get_untried_tools(self, action_type: str,
                          tried_tools: List[str],
                          available_tools: List[str]) -> List[str]:
        """Return available tools that haven't been tried for this action type."""
        tried_set = set(tried_tools)
        return [t for t in available_tools if t not in tried_set]

    # Minimum total attempts before a record contributes to hints.
    # Prevents noisy hints from 1-2 accidental successes/failures.
    MIN_SAMPLE_SIZE = 3

    def get_hint(self, action_type: str) -> str:
        """Generate a hint string for the model about what works.

        Only includes records with >= MIN_SAMPLE_SIZE total attempts.
        Sorts recommendations by success rate (best first) so the model
        sees the strongest signals at the top.
        """
        records = self._outcomes.get(action_type, [])
        if not records:
            return ""

        # Build (rate, text) tuples for sorting
        scored: List[tuple] = []
        for rec in records:
            total = rec.success_count + rec.fail_count
            if total < self.MIN_SAMPLE_SIZE:
                continue
            rate = rec.success_count / total if total > 0 else 0.0
            if rate == 1.0:
                text = f"use {rec.tool} ({rec.success_count}/{total} success)"
            elif rate == 0.0:
                text = f"Do NOT use {rec.tool} (0/{total} success)"
            else:
                text = f"{rec.tool}: {rate:.0%} success ({rec.success_count}/{total})"
            scored.append((rate, text))

        if not scored:
            return ""
        # Best tools first, worst last
        scored.sort(key=lambda x: x[0], reverse=True)
        parts = [text for _, text in scored]
        return f"For '{action_type}': " + ". ".join(parts) + "."

    def get_all_hints(self) -> str:
        """Generate a full hints block for injection into the system prompt.

        Sorts action types so categories with the strongest signals appear first.
        """
        hint_items: List[tuple] = []  # (best_rate, hint_text)
        for action_type, records in self._outcomes.items():
            h = self.get_hint(action_type)
            if not h:
                continue
            # Score this category by its best tool's success rate
            best_rate = 0.0
            for rec in records:
                total = rec.success_count + rec.fail_count
                if total >= self.MIN_SAMPLE_SIZE:
                    rate = rec.success_count / total
                    best_rate = max(best_rate, rate)
            hint_items.append((best_rate, f"- {h}"))

        if not hint_items:
            return ""
        # Categories with strongest evidence first
        hint_items.sort(key=lambda x: x[0], reverse=True)
        return (
            "\nLEARNED TOOL PREFERENCES (from past experience):\n"
            + "\n".join(text for _, text in hint_items)
            + "\n"
        )
