"""Deterministic browser automation engine.

Orchestrates multi-step form interactions (signup, login, form-fill) without
relying on the LLM for flow control.  The LLM is only optionally invoked to
infer values for unmapped fields.
"""
from __future__ import annotations

import asyncio
import concurrent.futures
import json
import logging
import random
import re
import secrets
import string
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from sovereign_titan.automation.field_map import map_fields_to_profile

logger = logging.getLogger("automation")

# ---------------------------------------------------------------------------
# Task-type detection (deterministic regex)
# ---------------------------------------------------------------------------

_SIGNUP_RE = re.compile(r"\b(sign\s*up|register|create\s*account|join)\b", re.I)
_LOGIN_RE = re.compile(r"\b(log\s*in|sign\s*in|authenticate)\b", re.I)
_FORM_RE = re.compile(r"\b(fill|complete|submit|apply)\b", re.I)
_URL_RE = re.compile(r"https?://[^\s]+")
_DOMAIN_RE = re.compile(r"\b(?:on|at|to|for)\s+([a-zA-Z0-9][-a-zA-Z0-9]*\.[a-zA-Z]{2,}(?:\.[a-zA-Z]{2,})?(?:/[^\s]*)?)", re.I)

# Preferred usernames in priority order
_PREFERRED_USERNAMES = ["TechW", "TechW95", "TECHw", "TechW_", "TechW99", "techw95", "Tech_W95"]


def _generate_password(length: int = 16) -> str:
    """Generate a strong random password."""
    alphabet = string.ascii_letters + string.digits + "!@#$%&*"
    # Ensure at least one of each required type
    pwd = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
        secrets.choice("!@#$%&*"),
    ]
    pwd += [secrets.choice(alphabet) for _ in range(length - 4)]
    random.shuffle(pwd)
    return "".join(pwd)


# ---------------------------------------------------------------------------
# Field discovery JavaScript
# ---------------------------------------------------------------------------

DISCOVER_FIELDS_JS = r"""(() => {
  const fields = [];
  document.querySelectorAll('input, select, textarea').forEach(el => {
    if (el.type === 'hidden' || el.type === 'submit') return;
    const rect = el.getBoundingClientRect();
    if (rect.width === 0 && rect.height === 0) return;
    const style = window.getComputedStyle(el);
    const visible = style.visibility !== 'hidden' && style.display !== 'none'
                    && style.opacity !== '0' && rect.top >= 0 && rect.top < window.innerHeight;
    const label = el.labels?.[0]?.textContent?.trim() ||
                  el.closest('label')?.textContent?.trim() ||
                  el.getAttribute('aria-label') || '';
    fields.push({
      tag: el.tagName.toLowerCase(),
      type: el.type || '',
      name: el.name || '',
      id: el.id || '',
      placeholder: el.placeholder || '',
      label: label,
      autocomplete: el.autocomplete || '',
      required: el.required,
      visible: visible,
      selector: el.id ? '#' + CSS.escape(el.id)
               : el.name ? '[name="' + el.name.replace(/"/g, '\\"') + '"]'
               : null,
    });
  });
  return JSON.stringify(fields);
})()"""

# JS to find the best *visible* submit button
FIND_SUBMIT_JS = r"""(() => {
  const candidates = document.querySelectorAll(
    'button[type="submit"], input[type="submit"], button:not([type])'
  );
  let btn = null;
  for (const c of candidates) {
    const r = c.getBoundingClientRect();
    if (r.width > 0 && r.height > 0 && window.getComputedStyle(c).visibility !== 'hidden') {
      btn = c; break;
    }
  }
  if (!btn) return null;
  // Build a unique selector — prefer id, then name, then tag with data attribute
  let sel;
  if (btn.id) {
    sel = '#' + CSS.escape(btn.id);
  } else if (btn.name) {
    sel = '[name="' + btn.name.replace(/"/g, '\\"') + '"]';
  } else {
    const uid = 'auto-' + Math.random().toString(36).slice(2, 10);
    btn.setAttribute('data-automation-target', uid);
    sel = '[data-automation-target="' + uid + '"]';
  }
  return JSON.stringify({selector: sel, text: (btn.textContent || '').trim().slice(0, 80)});
})()"""

# JS to find a Continue / Next / step-forward button (for wizard forms).
# Prefers short, exact-match button text (e.g. "Continue") over longer phrases
# like "Continue with Google" or "Sign up with SSO".
FIND_CONTINUE_JS = r"""(() => {
  const exact = /^(continue|next|proceed|sign\s*up|create\s*account|register|join|get\s*started|submit)$/i;
  const partial = /^(continue|next|proceed|sign\s*up|create\s*account|register|join|get\s*started|submit)\b/i;
  const candidates = document.querySelectorAll('button, input[type="submit"], a[role="button"]');

  function buildSel(c) {
    if (c.id) return '#' + CSS.escape(c.id);
    if (c.name) return '[name="' + c.name.replace(/"/g, '\\"') + '"]';
    if (c.getAttribute('data-testid'))
      return '[data-testid="' + c.getAttribute('data-testid').replace(/"/g, '\\"') + '"]';
    // Tag a unique data attribute so Playwright can find exactly this element
    const uid = 'auto-' + Math.random().toString(36).slice(2, 10);
    c.setAttribute('data-automation-target', uid);
    return '[data-automation-target="' + uid + '"]';
  }

  function isVisible(c) {
    const r = c.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && window.getComputedStyle(c).visibility !== 'hidden';
  }

  // Pass 1: exact match (just "Continue", "Next", etc.)
  for (const c of candidates) {
    if (!isVisible(c)) continue;
    const text = (c.textContent || c.value || '').trim();
    if (exact.test(text))
      return JSON.stringify({selector: buildSel(c), text: text.slice(0, 80)});
  }
  // Pass 2: starts-with match (e.g. "Continue to payment")
  for (const c of candidates) {
    if (!isVisible(c)) continue;
    const text = (c.textContent || c.value || '').trim();
    // Skip social/OAuth buttons
    if (/with\s+(google|github|facebook|apple|microsoft|sso)/i.test(text)) continue;
    if (partial.test(text))
      return JSON.stringify({selector: buildSel(c), text: text.slice(0, 80)});
  }
  return null;
})()"""

# JS to find Google/social sign-in buttons
FIND_GOOGLE_SIGNIN_JS = r"""(() => {
  const patterns = /sign\s*(in|up)\s*with\s*google|continue\s*with\s*google|google/i;
  const candidates = document.querySelectorAll('button, a, [role="button"]');
  for (const c of candidates) {
    const r = c.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    if (window.getComputedStyle(c).visibility === 'hidden') continue;
    const text = (c.textContent || c.value || '').trim();
    const ariaLabel = (c.getAttribute('aria-label') || '').trim();
    if (!patterns.test(text) && !patterns.test(ariaLabel)) continue;
    let sel;
    if (c.id) {
      sel = '#' + CSS.escape(c.id);
    } else if (c.getAttribute('data-testid')) {
      sel = '[data-testid="' + c.getAttribute('data-testid').replace(/"/g, '\\"') + '"]';
    } else {
      const uid = 'auto-' + Math.random().toString(36).slice(2, 10);
      c.setAttribute('data-automation-target', uid);
      sel = '[data-automation-target="' + uid + '"]';
    }
    return JSON.stringify({selector: sel, text: text.slice(0, 80)});
  }
  return null;
})()"""

# JS to detect success/error after submission
VERIFY_JS = r"""(() => {
  const url = location.href;
  const errs = document.querySelectorAll(
    '[class*="error"], [class*="invalid"], [class*="alert-danger"], [role="alert"]'
  );
  const errTexts = Array.from(errs).map(e => e.textContent.trim()).filter(Boolean).slice(0, 3);
  const body = document.body?.innerText?.slice(0, 500) || '';
  return JSON.stringify({url, errorTexts: errTexts, bodySnippet: body});
})()"""


# ---------------------------------------------------------------------------
# State machine
# ---------------------------------------------------------------------------

class AutomationState(str, Enum):
    IDLE = "idle"
    NAVIGATING = "navigating"
    DISCOVERING = "discovering"
    MAPPING = "mapping"
    WAITING_CONFIRMATION = "waiting_confirmation"
    FILLING = "filling"
    SUBMITTING = "submitting"
    VERIFYING = "verifying"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AutomationTask:
    """Represents a single automation run."""

    __slots__ = (
        "id", "description", "url", "task_type", "state",
        "fields", "submit_selector", "log", "created_at", "error",
        "headless", "credentials",
    )

    def __init__(self, description: str, url: str, task_type: str):
        self.id: str = uuid.uuid4().hex[:12]
        self.description = description
        self.url = url
        self.task_type = task_type
        self.state = AutomationState.IDLE
        self.fields: List[Dict[str, Any]] = []
        self.submit_selector: Optional[str] = None
        self.log: List[Dict[str, Any]] = []
        self.created_at = datetime.now(timezone.utc)
        self.error: Optional[str] = None
        self.headless: bool = False
        self.credentials: Dict[str, str] = {}  # generated creds: {username, password, email}

    def to_dict(self) -> Dict[str, Any]:
        d = {
            "id": self.id,
            "description": self.description,
            "url": self.url,
            "task_type": self.task_type,
            "state": self.state.value,
            "fields": _mask_password_fields(self.fields),
            "log": self.log,
            "created_at": self.created_at.isoformat(),
            "error": self.error,
        }
        # Include credentials in completed/failed tasks so user can see what was used
        if self.credentials:
            creds = dict(self.credentials)
            if "password" in creds:
                creds["password"] = "\u2022" * 8  # mask in task list
            d["credentials"] = creds
        return d


def _mask_password_fields(fields: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return fields with password values replaced by bullets."""
    out = []
    for f in fields:
        f = dict(f)
        pkey = f.get("profile_key") or ""
        ftype = (f.get("type") or "").lower()
        if "password" in pkey or ftype == "password":
            if f.get("value"):
                f["value"] = "\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022"
        out.append(f)
    return out


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

class AutomationEngine:
    """Deterministic browser automation engine.

    All browser interaction is routed through the existing ``browser_interact``
    tool in *tool_registry*.  The LLM (*model_nexus*) is only used to infer
    values for fields that can't be mapped deterministically.
    """

    def __init__(
        self,
        tool_registry: Any,
        user_profile: Any,
        model_nexus: Any = None,
    ):
        self.tool_registry = tool_registry
        self.user_profile = user_profile
        self.model_nexus = model_nexus
        self.active_tasks: Dict[str, AutomationTask] = {}
        self._event_queues: Dict[str, asyncio.Queue] = {}
        self._confirm_events: Dict[str, asyncio.Event] = {}
        self._confirm_overrides: Dict[str, Optional[Dict[str, str]]] = {}
        # Single-thread executor so all Playwright sync API calls happen in the
        # same thread — avoids "Sync API inside asyncio loop" errors.
        self._browser_executor = concurrent.futures.ThreadPoolExecutor(
            max_workers=1, thread_name_prefix="automation-browser",
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def start(self, description: str, headless: bool = False) -> AutomationTask:
        """Parse *description*, create a task, and kick off the run loop.

        Args:
            description: Natural-language task (e.g. "log in to github.com")
            headless: If False (default), open a visible browser window so the
                      user can watch the automation.  If True, run headlessly.
        """
        url, task_type, cleaned = _parse_task(description)
        task = AutomationTask(cleaned, url, task_type)
        task.headless = headless  # store for _ensure_browser_mode
        self.active_tasks[task.id] = task
        self._event_queues[task.id] = asyncio.Queue()
        self._confirm_events[task.id] = asyncio.Event()
        # Run in background so start() returns immediately
        asyncio.ensure_future(self._run_safe(task))
        return task

    async def confirm(self, task_id: str, field_overrides: Optional[Dict[str, str]] = None):
        """User approved mapped fields.  Optionally override specific values."""
        if task_id not in self._confirm_events:
            raise ValueError(f"No active task {task_id}")
        self._confirm_overrides[task_id] = field_overrides
        self._confirm_events[task_id].set()

    async def cancel(self, task_id: str):
        """Cancel a running automation."""
        task = self.active_tasks.get(task_id)
        if not task:
            raise ValueError(f"No active task {task_id}")
        task.state = AutomationState.CANCELLED
        self._emit(task, "cancelled", {"message": "Automation cancelled by user"})
        # Unblock any waiting confirm
        evt = self._confirm_events.get(task_id)
        if evt:
            evt.set()

    def get_event_queue(self, task_id: str) -> Optional[asyncio.Queue]:
        return self._event_queues.get(task_id)

    def list_tasks(self) -> List[Dict[str, Any]]:
        return [t.to_dict() for t in self.active_tasks.values()]

    # ------------------------------------------------------------------
    # Event helpers
    # ------------------------------------------------------------------

    def _emit(self, task: AutomationTask, event_type: str, data: Dict[str, Any]):
        entry = {
            "type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **data,
        }
        task.log.append(entry)
        q = self._event_queues.get(task.id)
        if q:
            q.put_nowait(entry)
        logger.info("[%s] %s: %s", task.id, event_type, data.get("message", ""))

    # ------------------------------------------------------------------
    # Orchestration loop
    # ------------------------------------------------------------------

    async def _run_safe(self, task: AutomationTask):
        """Wrapper that catches exceptions and marks the task failed."""
        try:
            await self._run(task)
        except Exception as exc:
            logger.exception("Automation %s failed", task.id)
            task.state = AutomationState.FAILED
            task.error = str(exc)
            self._emit(task, "failed", {"message": f"Automation error: {exc}"})

    async def _run(self, task: AutomationTask):
        """Main deterministic orchestration loop.

        Supports both single-page forms and multi-step wizards.  After user
        confirmation, it loops: fill visible fields → click continue/next →
        wait for new fields → repeat until final submission or no more steps.
        """
        MAX_STEPS = 10  # safety cap

        # 1. Navigate
        await self._navigate(task)
        if task.state == AutomationState.CANCELLED:
            return

        # 1b. Try Google Sign-in first (if Chrome linked to Google account)
        if task.task_type in ("signup", "login"):
            google_done = await self._try_google_signin(task)
            if google_done:
                self._log_credentials(task)
                return

        # 2. Discover ALL form fields across all visible steps
        await self._discover_fields(task)
        if task.state == AutomationState.CANCELLED:
            return

        # 3. Map fields to profile
        await self._map_fields(task)
        if task.state == AutomationState.CANCELLED:
            return

        # 4. Wait for user confirmation
        task.state = AutomationState.WAITING_CONFIRMATION
        self._emit(task, "confirm_required", {
            "message": "Please review the mapped fields and confirm",
            "fields": _mask_password_fields(task.fields),
        })

        evt = self._confirm_events.get(task.id)
        if evt:
            await evt.wait()

        if task.state == AutomationState.CANCELLED:
            return

        # Apply any overrides
        overrides = self._confirm_overrides.pop(task.id, None)
        if overrides:
            for field in task.fields:
                sel = field.get("selector") or ""
                if sel in overrides:
                    field["value"] = overrides[sel]

        # 5. Multi-step fill loop
        filled_selectors = set()
        for step in range(MAX_STEPS):
            if task.state == AutomationState.CANCELLED:
                return

            # Re-discover currently visible fields (wizard may have revealed new ones)
            if step > 0:
                self._emit(task, "discovering", {
                    "message": f"Step {step + 1}: Discovering new fields..."
                })
                result = await self._browser_action(
                    action="evaluate", script=DISCOVER_FIELDS_JS,
                )
                if result.success:
                    raw = result.output
                    if isinstance(raw, str) and raw.startswith("JavaScript result:"):
                        raw = raw[len("JavaScript result:"):].strip()
                    try:
                        new_fields = json.loads(raw)
                    except (json.JSONDecodeError, TypeError):
                        new_fields = []

                    if new_fields:
                        # Update visibility on existing fields
                        vis_map = {f.get("selector"): f.get("visible", True) for f in new_fields}
                        for f in task.fields:
                            sel = f.get("selector")
                            if sel and sel in vis_map:
                                f["visible"] = vis_map[sel]

                        # Merge truly new fields
                        existing_sels = {f.get("selector") for f in task.fields}
                        novel = [f for f in new_fields
                                 if f.get("selector") and f["selector"] not in existing_sels]
                        if novel:
                            profile = {}
                            if self.user_profile:
                                profile = self.user_profile.get_profile()
                            site = _extract_site(task.url)
                            mapped_novel = map_fields_to_profile(novel, profile, site)
                            task.fields.extend(mapped_novel)
                            self._emit(task, "fields_discovered", {
                                "message": f"Found {len(mapped_novel)} new fields in step {step + 1}",
                                "field_count": len(mapped_novel),
                            })

                await self._take_screenshot(task, f"step_{step + 1}")

            # Fill only VISIBLE unfilled fields that have values
            unfilled = [f for f in task.fields
                        if f.get("value") and f.get("selector")
                        and f["selector"] not in filled_selectors
                        and f.get("visible", True)]

            if not unfilled and step > 0:
                # No new fields to fill — we already clicked a submit/continue
                # button on the previous step, so go straight to verify
                # (don't try to find/click another submit button)
                self._emit(task, "log", {
                    "message": f"No new fillable fields at step {step + 1}, verifying result..."
                })
                await self._verify(task)
                return

            await self._fill_fields_subset(task, unfilled, filled_selectors)

            # Check for visible required fields that are still empty
            empty_required = [f for f in task.fields
                              if f.get("visible", True) and f.get("required")
                              and not f.get("value") and f.get("selector")
                              and f["selector"] not in filled_selectors]
            if empty_required:
                labels = [f.get("label") or f.get("name") or f.get("selector")
                          for f in empty_required]
                task.state = AutomationState.FAILED
                task.error = f"Required fields have no value: {', '.join(labels)}. Add credentials to your profile or provide values during confirmation."
                self._emit(task, "failed", {"message": task.error})
                return

            # Try to click Continue/Next (wizard step)
            cont_result = await self._browser_action(
                action="evaluate", script=FIND_CONTINUE_JS,
            )
            cont_info = None
            if cont_result.success:
                cont_raw = cont_result.output
                if isinstance(cont_raw, str) and cont_raw.startswith("JavaScript result:"):
                    cont_raw = cont_raw[len("JavaScript result:"):].strip()
                try:
                    cont_info = json.loads(cont_raw)
                except (json.JSONDecodeError, TypeError):
                    pass

            if cont_info and cont_info.get("selector"):
                btn_text = cont_info.get("text", "Continue")
                self._emit(task, "log", {
                    "message": f"Clicking \"{btn_text}\" to proceed..."
                })
                click_result = await self._browser_action(
                    action="click", selector=cont_info["selector"],
                )
                if click_result.success:
                    # Wait for next step to load
                    await asyncio.sleep(1.5)
                    continue
                else:
                    self._emit(task, "log", {
                        "message": f"Click failed: {click_result.error}, trying Enter"
                    })
                    await self._browser_action(action="press", key="Enter")
                    await asyncio.sleep(1.5)
                    continue
            else:
                # No continue button visible — try scrolling down to reveal it
                self._emit(task, "log", {
                    "message": "No continue button visible, scrolling down..."
                })
                await self._browser_action(
                    action="evaluate",
                    script="window.scrollBy(0, 400)",
                )
                await asyncio.sleep(0.8)

                # Re-check after scroll
                cont_result2 = await self._browser_action(
                    action="evaluate", script=FIND_CONTINUE_JS,
                )
                cont_info2 = None
                if cont_result2.success:
                    raw2 = cont_result2.output
                    if isinstance(raw2, str) and raw2.startswith("JavaScript result:"):
                        raw2 = raw2[len("JavaScript result:"):].strip()
                    try:
                        cont_info2 = json.loads(raw2)
                    except (json.JSONDecodeError, TypeError):
                        pass

                if cont_info2 and cont_info2.get("selector"):
                    btn_text = cont_info2.get("text", "Continue")
                    self._emit(task, "log", {
                        "message": f"Found \"{btn_text}\" after scroll, clicking..."
                    })
                    await self._browser_action(
                        action="click", selector=cont_info2["selector"],
                    )
                    await asyncio.sleep(1.5)
                    continue
                else:
                    # Still nothing — this is truly the final step
                    break

        if task.state == AutomationState.CANCELLED:
            return

        # 6. Final submit
        await self._submit(task)
        if task.state == AutomationState.CANCELLED:
            return

        # 7. Verify
        await self._verify(task)

        # 8. Save credentials to profile (signup tasks only) and log them
        self._save_credentials_to_profile(task)
        self._log_credentials(task)

    # ------------------------------------------------------------------
    # Internal steps
    # ------------------------------------------------------------------

    async def _ensure_browser_mode(self, task: AutomationTask):
        """Ensure browser is alive, in the correct headless/headed mode, and
        using Chrome profile for Google sign-in support."""
        headless = getattr(task, "headless", False)
        tool = self.tool_registry.get("browser_interact")
        if not tool:
            return
        browser = tool._browser
        loop = asyncio.get_event_loop()

        # For automation, always use Chrome profile (enables Google sign-in)
        want_profile = True

        # Check if browser is alive (page might have been closed)
        needs_restart = False
        if not browser._initialized:
            browser.headless = headless
            browser.use_chrome_profile = want_profile
            return  # _ensure_browser in browser_interact will start it on first action
        else:
            # Verify it's actually alive — first try ensure_active_page, then check
            try:
                def _check():
                    browser.ensure_active_page()
                    browser.page.url  # will throw if still broken
                await loop.run_in_executor(self._browser_executor, _check)
            except Exception:
                needs_restart = True

        profile_mismatch = getattr(browser, "use_chrome_profile", False) != want_profile
        if needs_restart or browser.headless != headless or profile_mismatch:
            # Full teardown + restart
            try:
                await loop.run_in_executor(self._browser_executor, browser.stop)
            except Exception:
                pass
            # Reset all state to ensure clean restart
            browser._initialized = False
            browser.playwright = None
            browser.browser = None
            browser.context = None
            browser.page = None
            browser.headless = headless
            browser.use_chrome_profile = want_profile
            await loop.run_in_executor(self._browser_executor, browser.start)
            mode_str = "headless" if headless else "headed (visible)"
            profile_str = " with Chrome profile" if want_profile else ""
            self._emit(task, "log", {"message": f"Browser started in {mode_str} mode{profile_str}"})

    async def _navigate(self, task: AutomationTask):
        await self._ensure_browser_mode(task)

        # Maximize browser window for better visibility
        if not getattr(task, "headless", False):
            await self._browser_action(
                action="evaluate",
                script="window.moveTo(0,0); window.resizeTo(screen.availWidth, screen.availHeight);",
            )

        task.state = AutomationState.NAVIGATING
        self._emit(task, "navigating", {"message": f"Navigating to {task.url}"})

        result = await self._browser_action(action="goto", url=task.url)
        if not result.success:
            raise RuntimeError(f"Navigation failed: {result.error}")

        self._emit(task, "navigated", {"message": f"Page loaded: {result.output}"})

        # Take screenshot
        await self._take_screenshot(task, "after_navigation")

    async def _discover_fields(self, task: AutomationTask):
        task.state = AutomationState.DISCOVERING
        self._emit(task, "discovering", {"message": "Discovering form fields..."})

        result = await self._browser_action(action="evaluate", script=DISCOVER_FIELDS_JS)
        if not result.success:
            raise RuntimeError(f"Field discovery failed: {result.error}")

        raw = result.output
        # The evaluate action returns "JavaScript result: <json>"
        if isinstance(raw, str) and raw.startswith("JavaScript result:"):
            raw = raw[len("JavaScript result:"):].strip()

        try:
            fields = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            fields = []

        task.fields = fields

        # Also find submit button
        sub_result = await self._browser_action(action="evaluate", script=FIND_SUBMIT_JS)
        if sub_result.success:
            sub_raw = sub_result.output
            if isinstance(sub_raw, str) and sub_raw.startswith("JavaScript result:"):
                sub_raw = sub_raw[len("JavaScript result:"):].strip()
            try:
                sub_info = json.loads(sub_raw)
                if sub_info:
                    task.submit_selector = sub_info.get("selector")
            except (json.JSONDecodeError, TypeError):
                pass

        self._emit(task, "fields_discovered", {
            "message": f"Found {len(fields)} form fields",
            "field_count": len(fields),
            "submit_found": task.submit_selector is not None,
        })

    async def _map_fields(self, task: AutomationTask):
        task.state = AutomationState.MAPPING
        self._emit(task, "mapping", {"message": "Mapping fields to profile..."})

        profile = {}
        if self.user_profile:
            profile = self.user_profile.get_profile()

        # Extract site from URL
        site = _extract_site(task.url)
        task.fields = map_fields_to_profile(task.fields, profile, site)

        # Auto-generate password and username for signup tasks
        if task.task_type == "signup":
            self._auto_generate_credentials(task)

        mapped = sum(1 for f in task.fields if f.get("value"))
        unmapped = len(task.fields) - mapped

        # For unmapped required fields, try LLM inference
        if self.model_nexus and unmapped > 0:
            await self._infer_unmapped(task, profile)
            mapped = sum(1 for f in task.fields if f.get("value"))
            unmapped = len(task.fields) - mapped

        self._emit(task, "fields_mapped", {
            "message": f"Mapped {mapped}/{mapped + unmapped} fields from profile",
            "mapped": mapped,
            "unmapped": unmapped,
        })

    def _auto_generate_credentials(self, task: AutomationTask):
        """Auto-generate password and username for signup tasks when missing."""
        for field in task.fields:
            pk = field.get("profile_key") or ""
            ftype = (field.get("type") or "").lower()

            # Auto-generate password
            if ("password" in pk or ftype == "password") and not field.get("value"):
                generated_pwd = _generate_password()
                field["value"] = generated_pwd
                field["profile_key"] = "auto_generated"
                task.credentials["password"] = generated_pwd
                self._emit(task, "log", {
                    "message": "Auto-generated secure password for signup"
                })

            # Auto-generate username from preferred list
            if pk == "account.username" and not field.get("value"):
                # Use first preferred username
                username = _PREFERRED_USERNAMES[0]
                field["value"] = username
                field["profile_key"] = "auto_generated"
                task.credentials["username"] = username
                self._emit(task, "log", {
                    "message": f"Using preferred username: {username}"
                })

        # Track email in credentials for logging
        for field in task.fields:
            if field.get("profile_key") == "email" and field.get("value"):
                task.credentials["email"] = field["value"]
                break

    async def _infer_unmapped(self, task: AutomationTask, profile: Dict[str, Any]):
        """Use LLM to guess values for unmapped fields."""
        safe_profile = {k: v for k, v in profile.items() if k not in ("ssn", "accounts")}

        for field in task.fields:
            if field.get("value") or not field.get("required"):
                continue
            prompt = (
                f"Given this user profile: {json.dumps(safe_profile, default=str)}\n"
                f"What value should fill this form field?\n"
                f"  Name: {field.get('name')}\n"
                f"  Label: {field.get('label')}\n"
                f"  Placeholder: {field.get('placeholder')}\n"
                f"  Type: {field.get('type')}\n"
                f"Reply with ONLY the value, nothing else. "
                f"If you cannot determine a value, reply with SKIP."
            )
            try:
                response = self.model_nexus.generate(prompt, max_tokens=50)
                text = (response if isinstance(response, str)
                        else getattr(response, "text", str(response))).strip()
                if text and text.upper() != "SKIP":
                    field["value"] = text
                    field["profile_key"] = "llm_inferred"
            except Exception as exc:
                logger.debug("LLM inference failed for field %s: %s",
                             field.get("name"), exc)

    async def _fill_fields(self, task: AutomationTask):
        task.state = AutomationState.FILLING
        self._emit(task, "filling", {"message": "Filling form fields..."})

        for field in task.fields:
            value = field.get("value")
            selector = field.get("selector")
            if not value or not selector:
                continue

            is_pwd = (field.get("type") or "").lower() == "password" or \
                     "password" in (field.get("profile_key") or "")
            display = "\u2022\u2022\u2022\u2022" if is_pwd else value[:40]

            tag = (field.get("tag") or "").lower()
            if tag == "select":
                result = await self._browser_action(
                    action="select_option", selector=selector, value=value,
                )
            else:
                result = await self._browser_action(
                    action="fill", selector=selector, value=value,
                )

            label = field.get("label") or field.get("name") or selector
            if result.success:
                self._emit(task, "field_filled", {
                    "message": f"Filled \"{label}\" \u2192 {display}",
                    "selector": selector,
                })
            else:
                self._emit(task, "field_fill_error", {
                    "message": f"Failed to fill \"{label}\": {result.error}",
                    "selector": selector,
                })

        await self._take_screenshot(task, "after_fill")

    async def _fill_fields_subset(
        self, task: AutomationTask,
        fields: List[Dict[str, Any]],
        filled_selectors: set,
    ):
        """Fill a subset of fields and record which selectors were filled."""
        task.state = AutomationState.FILLING
        if not fields:
            return
        self._emit(task, "filling", {
            "message": f"Filling {len(fields)} field(s)..."
        })

        for field in fields:
            value = field.get("value")
            selector = field.get("selector")
            if not value or not selector:
                continue

            is_pwd = (field.get("type") or "").lower() == "password" or \
                     "password" in (field.get("profile_key") or "")
            display = "\u2022\u2022\u2022\u2022" if is_pwd else value[:40]

            tag = (field.get("tag") or "").lower()
            if tag == "select":
                result = await self._browser_action(
                    action="select_option", selector=selector, value=value,
                )
            else:
                result = await self._browser_action(
                    action="fill", selector=selector, value=value,
                )

            label = field.get("label") or field.get("name") or selector
            if result.success:
                filled_selectors.add(selector)
                self._emit(task, "field_filled", {
                    "message": f"Filled \"{label}\" \u2192 {display}",
                    "selector": selector,
                })
            else:
                self._emit(task, "field_fill_error", {
                    "message": f"Failed to fill \"{label}\": {result.error}",
                    "selector": selector,
                })

    async def _submit(self, task: AutomationTask):
        task.state = AutomationState.SUBMITTING

        if not task.submit_selector:
            self._emit(task, "log", {"message": "No submit button found, trying Enter key"})
            await self._browser_action(action="press", key="Enter")
        else:
            self._emit(task, "submitting", {
                "message": f"Clicking submit: {task.submit_selector}",
            })
            result = await self._browser_action(
                action="click", selector=task.submit_selector,
            )
            if not result.success:
                self._emit(task, "log", {
                    "message": f"Submit click failed ({result.error}), trying Enter",
                })
                await self._browser_action(action="press", key="Enter")

        self._emit(task, "submitted", {"message": "Form submitted"})

        # Wait for page load
        await asyncio.sleep(2.5)
        await self._take_screenshot(task, "after_submit")

    async def _verify(self, task: AutomationTask):
        task.state = AutomationState.VERIFYING
        self._emit(task, "verifying", {"message": "Verifying result..."})

        result = await self._browser_action(action="evaluate", script=VERIFY_JS)
        if not result.success:
            task.state = AutomationState.FAILED
            task.error = "Verification script failed"
            self._emit(task, "failed", {"message": "Could not verify result"})
            return

        raw = result.output
        if isinstance(raw, str) and raw.startswith("JavaScript result:"):
            raw = raw[len("JavaScript result:"):].strip()

        try:
            info = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            info = {}

        error_texts = info.get("errorTexts", [])
        body = (info.get("bodySnippet") or "").lower()
        current_url = info.get("url", "")

        success_indicators = ["welcome", "thank you", "dashboard", "success",
                              "account created", "logged in", "profile"]
        has_success = any(s in body for s in success_indicators)
        url_changed = current_url != task.url
        has_errors = len(error_texts) > 0

        # Detect external OAuth redirects (not actual success)
        from urllib.parse import urlparse
        orig_domain = urlparse(task.url).netloc.lower()
        curr_domain = urlparse(current_url).netloc.lower()
        oauth_domains = ["accounts.google.com", "login.microsoftonline.com",
                         "appleid.apple.com", "facebook.com", "login.facebook.com"]
        is_external_oauth = (orig_domain != curr_domain and
                             any(d in curr_domain for d in oauth_domains))

        if has_errors and not has_success:
            task.state = AutomationState.FAILED
            task.error = "; ".join(error_texts[:3])
            self._emit(task, "failed", {
                "message": f"Form errors detected: {task.error}",
                "errors": error_texts,
            })
        elif is_external_oauth:
            # Redirected to OAuth provider — not actual form completion
            task.state = AutomationState.FAILED
            task.error = f"Redirected to external OAuth ({curr_domain}) instead of completing the form"
            self._emit(task, "failed", {
                "message": task.error,
                "url": current_url,
            })
        elif has_success or url_changed:
            task.state = AutomationState.COMPLETED
            msg = "Success"
            if url_changed:
                msg += f" \u2014 redirected to {current_url}"
            self._emit(task, "completed", {"message": msg, "url": current_url})
        else:
            # Ambiguous — mark completed with note
            task.state = AutomationState.COMPLETED
            self._emit(task, "completed", {
                "message": "Submitted \u2014 please verify the result manually",
                "url": current_url,
            })

        await self._take_screenshot(task, "final")

    def _get_google_email(self) -> str:
        """Get the Google account email from the user profile.

        Checks ``google_account`` first, falls back to the main ``email`` field.
        """
        if not self.user_profile:
            return ""
        profile = self.user_profile.get_profile()
        return profile.get("google_account") or profile.get("email") or ""

    def _get_system_pin(self) -> str:
        """Get the system PIN from user profile (used for password manager unlock etc.)."""
        if not self.user_profile:
            return ""
        return self.user_profile.get_profile().get("system_pin") or ""

    async def _try_google_signin(self, task: AutomationTask) -> bool:
        """Try to sign in/up using Google OAuth button.

        If Chrome is linked to the user's Google account, clicking
        "Continue with Google" / "Sign in with Google" often just works.
        Returns True if sign-in succeeded, False to fall back to form fill.
        """
        google_email = self._get_google_email()
        if not google_email:
            self._emit(task, "log", {
                "message": "No Google account in profile — skipping Google sign-in"
            })
            return False

        self._emit(task, "log", {
            "message": f"Checking for Google sign-in option (account: {google_email})..."
        })

        result = await self._browser_action(
            action="evaluate", script=FIND_GOOGLE_SIGNIN_JS,
        )
        if not result.success:
            return False

        raw = result.output
        if isinstance(raw, str) and raw.startswith("JavaScript result:"):
            raw = raw[len("JavaScript result:"):].strip()

        try:
            btn_info = json.loads(raw) if raw and raw != "null" else None
        except (json.JSONDecodeError, TypeError):
            btn_info = None

        if not btn_info or not btn_info.get("selector"):
            self._emit(task, "log", {
                "message": "No Google sign-in button found, using form fill"
            })
            return False

        btn_text = btn_info.get("text", "Google Sign-in")
        self._emit(task, "log", {
            "message": f"Found \"{btn_text}\" — attempting Google sign-in..."
        })

        # Click the Google sign-in button
        click_result = await self._browser_action(
            action="click", selector=btn_info["selector"],
        )
        if not click_result.success:
            self._emit(task, "log", {
                "message": f"Google sign-in click failed: {click_result.error}, falling back to form fill"
            })
            return False

        # Wait for Google OAuth page to load
        await asyncio.sleep(3)
        await self._take_screenshot(task, "google_oauth")

        # Check if we're on Google's sign-in page
        current_url = await self._get_current_url()

        if "accounts.google.com" in current_url:
            # Try the account picker first (pre-authenticated sessions show email list)
            success = await self._google_account_picker(task, google_email)
            if success:
                return True

            # Not in account picker — try filling in the sign-in form
            success = await self._google_sign_in_form(task, google_email)
            if success:
                return True

            # Timed out or failed — fall back
            self._emit(task, "log", {
                "message": "Google sign-in timed out, falling back to form fill"
            })
            try:
                await self._browser_action(action="goto", url=task.url)
                await asyncio.sleep(2)
            except Exception as e:
                self._emit(task, "log", {"message": f"Navigation back failed: {e}"})
            return False

        # If URL changed but not to Google — might have auto-signed-in
        orig_domain = task.url.split("/")[2] if "/" in task.url else task.url
        if orig_domain in current_url:
            task.credentials["method"] = "google_oauth"
            task.credentials["email"] = google_email
            task.state = AutomationState.COMPLETED
            self._emit(task, "completed", {
                "message": "Signed in with Google successfully",
                "url": current_url,
            })
            await self._take_screenshot(task, "final")
            return True

        return False

    async def _get_current_url(self) -> str:
        """Get the current page URL, handling format variations."""
        url_result = await self._browser_action(action="get_url")
        if not url_result.success:
            return ""
        url = url_result.output or ""
        if isinstance(url, str) and "Current URL:" in url:
            url = url.replace("Current URL:", "").strip()
        return url

    async def _google_account_picker(self, task: AutomationTask, google_email: str) -> bool:
        """Try to select the user's email in Google's account picker.

        Returns True if sign-in completed successfully.
        """
        # Extract the email username for substring matching
        email_user = google_email.split("@")[0] if "@" in google_email else google_email

        self._emit(task, "log", {
            "message": f"On Google sign-in page — looking for {google_email}..."
        })

        await asyncio.sleep(2)
        select_js = r"""((emailUser, fullEmail) => {
          // Account picker: look for email in data attributes or text
          const items = document.querySelectorAll('[data-email], [data-identifier], li, div[role="link"]');
          for (const el of items) {
            const email = el.getAttribute('data-email') || el.getAttribute('data-identifier') || '';
            const text = el.textContent || '';
            if (email.includes(emailUser) || text.includes(emailUser)
                || email.includes(fullEmail) || text.includes(fullEmail)) {
              el.click();
              return 'clicked';
            }
          }
          // Also try links/buttons with email text
          const all = document.querySelectorAll('a, button, div[tabindex]');
          for (const el of all) {
            if ((el.textContent || '').includes(emailUser)
                || (el.textContent || '').includes(fullEmail)) {
              el.click();
              return 'clicked';
            }
          }
          return 'not_found';
        })""" + f"({json.dumps(email_user)}, {json.dumps(google_email)})"

        click_result = await self._browser_action(action="evaluate", script=select_js)
        clicked = click_result.success and "clicked" in (click_result.output or "")

        if clicked:
            self._emit(task, "log", {
                "message": f"Selected {google_email} in Google account picker"
            })
        else:
            self._emit(task, "log", {
                "message": "Email not found in account picker"
            })
            return False

        # Wait for redirect back
        return await self._wait_for_google_redirect(task, google_email)

    async def _google_sign_in_form(self, task: AutomationTask, google_email: str) -> bool:
        """Fill Google's sign-in form (email input, then password) when not pre-authenticated.

        Returns True if sign-in completed successfully.
        """
        self._emit(task, "log", {
            "message": "Attempting to sign in to Google with saved credentials..."
        })

        # Step 1: Fill email on the Google sign-in page
        email_filled = False
        for selector in ['input[type="email"]', '#identifierId', 'input[name="identifier"]']:
            fill_result = await self._browser_action(
                action="fill", selector=selector, value=google_email,
            )
            if fill_result.success:
                email_filled = True
                break

        if not email_filled:
            self._emit(task, "log", {
                "message": "Could not find Google email input field"
            })
            return False

        # Click Next
        await self._browser_action(action="press", key="Enter")
        await asyncio.sleep(3)
        await self._take_screenshot(task, "google_email_entered")

        # Check if we need a password
        current_url = await self._get_current_url()
        if "accounts.google.com" not in current_url:
            # Already redirected — success
            return await self._complete_google_signin(task, google_email, current_url)

        # Step 2: Try to fill password
        google_creds = None
        if self.user_profile:
            google_creds = self.user_profile.get_credentials_for_site("google.com")

        if google_creds and google_creds.get("password"):
            for selector in ['input[type="password"]', 'input[name="Passwd"]', '#password input']:
                fill_result = await self._browser_action(
                    action="fill", selector=selector, value=google_creds["password"],
                )
                if fill_result.success:
                    self._emit(task, "log", {"message": "Entered Google password"})
                    await self._browser_action(action="press", key="Enter")
                    await asyncio.sleep(4)
                    break
        else:
            self._emit(task, "log", {
                "message": "No Google password in profile — waiting for manual sign-in..."
            })

        # Wait for redirect back from Google
        return await self._wait_for_google_redirect(task, google_email)

    async def _wait_for_google_redirect(self, task: AutomationTask, google_email: str) -> bool:
        """Wait up to ~60s for Google OAuth to redirect back to original site."""
        for _ in range(40):
            await asyncio.sleep(1.5)
            check_url = await self._get_current_url()
            if "accounts.google.com" not in check_url:
                return await self._complete_google_signin(task, google_email, check_url)
        return False

    async def _complete_google_signin(self, task: AutomationTask, google_email: str, url: str) -> bool:
        """Mark Google sign-in as complete."""
        self._emit(task, "log", {
            "message": f"Google sign-in completed, redirected to: {url[:80]}"
        })
        await self._take_screenshot(task, "after_google_signin")
        task.credentials["method"] = "google_oauth"
        task.credentials["email"] = google_email
        task.state = AutomationState.COMPLETED
        self._emit(task, "completed", {
            "message": "Signed in with Google successfully",
            "url": url,
        })
        # Save Google-linked account to profile
        self._save_credentials_to_profile(task)
        self._log_credentials(task)
        await self._take_screenshot(task, "final")
        return True

    def _save_credentials_to_profile(self, task: AutomationTask):
        """Save account credentials back to the user profile.

        Saves for signup tasks and Google OAuth sign-ins that completed.
        """
        if not self.user_profile or not task.credentials:
            return
        if task.state != AutomationState.COMPLETED:
            return
        # Save for signups (new accounts) and google oauth logins (link account)
        is_google = task.credentials.get("method") == "google_oauth"
        if task.task_type != "signup" and not is_google:
            return

        site = _extract_site(task.url)
        username = task.credentials.get("username", "")
        password = task.credentials.get("password", "")
        email = task.credentials.get("email", "")

        if not (username or password or email):
            return

        try:
            self.user_profile.add_or_update_account(
                site=site, username=username, password=password, email=email,
            )
            self._emit(task, "log", {
                "message": f"Saved credentials for {site} to your profile"
            })
        except Exception as exc:
            logger.warning("Failed to save credentials to profile: %s", exc)

    def _log_credentials(self, task: AutomationTask):
        """Emit a log entry with the credentials used, so user can save them."""
        if not task.credentials:
            return
        creds = task.credentials
        lines = ["Credentials used for this automation:"]
        if creds.get("email"):
            lines.append(f"  Email: {creds['email']}")
        if creds.get("username"):
            lines.append(f"  Username: {creds['username']}")
        if creds.get("password"):
            lines.append(f"  Password: {creds['password']}")
        lines.append(f"  Site: {task.url}")
        self._emit(task, "credentials", {
            "message": "\n".join(lines),
            "credentials": creds,
            "site": task.url,
        })

    # ------------------------------------------------------------------
    # Google Password Manager
    # ------------------------------------------------------------------

    async def check_google_passwords(self, site: str) -> Optional[Dict[str, str]]:
        """Check Google Password Manager for saved credentials for a site.

        Navigates to passwords.google.com, searches for *site*, and
        retrieves the username/password if found.  Uses the system PIN
        from the user profile to unlock if needed.

        Returns ``{"username": ..., "password": ...}`` or ``None``.
        """
        google_email = self._get_google_email()
        if not google_email:
            logger.info("No Google account — cannot check password manager")
            return None

        system_pin = self._get_system_pin()

        # Navigate to Google Password Manager
        result = await self._browser_action(
            action="goto", url=f"https://passwords.google.com/search?q={site}",
        )
        if not result.success:
            return None

        await asyncio.sleep(3)

        # If redirected to sign-in, we might need to authenticate
        current_url = await self._get_current_url()
        if "accounts.google.com" in current_url:
            logger.info("Google Password Manager requires sign-in")
            return None

        # Check if PIN/password prompt appears (for password reveal)
        pin_check_js = r"""(() => {
          const inputs = document.querySelectorAll('input[type="password"], input[type="tel"]');
          for (const inp of inputs) {
            const label = (inp.getAttribute('aria-label') || '').toLowerCase();
            const placeholder = (inp.placeholder || '').toLowerCase();
            if (label.includes('pin') || placeholder.includes('pin')
                || label.includes('password') || label.includes('verify')) {
              return JSON.stringify({found: true, selector: inp.id ? '#' + inp.id
                : inp.name ? '[name="' + inp.name + '"]' : 'input[type="' + inp.type + '"]'});
            }
          }
          return JSON.stringify({found: false});
        })()"""

        pin_result = await self._browser_action(action="evaluate", script=pin_check_js)
        if pin_result.success:
            raw = pin_result.output or ""
            if isinstance(raw, str) and raw.startswith("JavaScript result:"):
                raw = raw[len("JavaScript result:"):].strip()
            try:
                pin_info = json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                pin_info = {}

            if pin_info.get("found") and system_pin:
                await self._browser_action(
                    action="fill", selector=pin_info["selector"], value=system_pin,
                )
                await self._browser_action(action="press", key="Enter")
                await asyncio.sleep(2)

        # Try to extract credentials from the page
        extract_js = r"""(() => {
          // Look for credential entries on the password manager page
          const entries = document.querySelectorAll(
            '[data-credential], .password-entry, tr, [role="listitem"]'
          );
          const results = [];
          for (const entry of entries) {
            const text = entry.textContent || '';
            // Look for username/email patterns
            const emailMatch = text.match(/[\w.+-]+@[\w.-]+/);
            const spans = entry.querySelectorAll('span, div, td');
            let username = '';
            let hasPassword = false;
            for (const s of spans) {
              const t = (s.textContent || '').trim();
              if (t.includes('@') || t.length > 3) username = username || t;
            }
            // Check if there's a show/copy password button
            const btns = entry.querySelectorAll('button, [role="button"]');
            for (const b of btns) {
              const bt = (b.textContent || '').toLowerCase();
              if (bt.includes('show') || bt.includes('copy') || bt.includes('password')) {
                hasPassword = true;
              }
            }
            if (emailMatch || username) {
              results.push({
                username: emailMatch ? emailMatch[0] : username,
                hasPassword: hasPassword
              });
            }
          }
          return JSON.stringify(results.slice(0, 5));
        })()"""

        extract_result = await self._browser_action(action="evaluate", script=extract_js)
        if extract_result.success:
            raw = extract_result.output or ""
            if isinstance(raw, str) and raw.startswith("JavaScript result:"):
                raw = raw[len("JavaScript result:"):].strip()
            try:
                entries = json.loads(raw)
                if entries and len(entries) > 0:
                    return {"username": entries[0].get("username", ""), "password": ""}
            except (json.JSONDecodeError, TypeError):
                pass

        return None

    # ------------------------------------------------------------------
    # Browser helpers
    # ------------------------------------------------------------------

    async def _browser_action(self, **kwargs) -> Any:
        """Execute a browser_interact tool action asynchronously.

        Uses a dedicated single-thread executor so every Playwright call runs
        in the same OS thread, avoiding "Sync API inside asyncio loop" errors.
        """
        tool = self.tool_registry.get("browser_interact")
        if not tool:
            from types import SimpleNamespace
            return SimpleNamespace(success=False, output=None, error="browser_interact tool not available")

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            self._browser_executor, lambda: tool.execute(**kwargs),
        )
        return result

    async def _take_screenshot(self, task: AutomationTask, label: str):
        """Take a screenshot and emit as an event."""
        result = await self._browser_action(action="screenshot")
        if result.success:
            path = None
            if hasattr(result, "metadata") and result.metadata:
                path = result.metadata.get("screenshot_path")
            self._emit(task, "screenshot", {
                "message": f"Screenshot: {label}",
                "label": label,
                "screenshot_path": path,
            })


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------

def _parse_task(description: str) -> tuple:
    """Extract (url, task_type, cleaned_description) from user input."""
    # Try to find a full URL
    url_match = _URL_RE.search(description)
    if url_match:
        url = url_match.group(0).rstrip(".,;!?)")
    else:
        # Try to find a domain name
        domain_match = _DOMAIN_RE.search(description)
        if domain_match:
            url = "https://" + domain_match.group(1)
        else:
            url = ""

    # Detect task type
    if _SIGNUP_RE.search(description):
        task_type = "signup"
    elif _LOGIN_RE.search(description):
        task_type = "login"
    elif _FORM_RE.search(description):
        task_type = "form_fill"
    else:
        task_type = "form_fill"

    return url, task_type, description.strip()


def _extract_site(url: str) -> str:
    """Extract the domain from a URL for credential lookup."""
    url = url.lower()
    if "://" in url:
        url = url.split("://", 1)[1]
    url = url.split("/", 1)[0]
    url = url.split(":", 1)[0]  # strip port
    return url
